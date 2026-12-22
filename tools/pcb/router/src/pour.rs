//! Power pours, for boards without planes: which net gets which copper.
//!
//! Every `AREA` net starts with the copper nearest to its own pads. Then, wherever two nets meet, the border moves
//! towards the one that loses less power per square mm there, which lowers the total for the currents given (`FLOW`).
//! A net without current (a reference plane) keeps what the others have no real use for, and wants the
//! copper across the board from the tracks. Outlines are smoothed, and KiCad does the exact fill.
use crate::sheet::{barrel, Grid, Mesh};
use crate::{bbox, ru, seg_d, poly_d, MULTI, P};
use std::cmp::Reverse;
use std::collections::BinaryHeap;

const H: f64 = 0.5; // cell size, mm
const PITCH: f64 = 3.0; // stitching vias; twice that where a net carries no current
const NEAR: f64 = 1.6; // the same, beside an SMD pad that current changes layer at
const AMPS: f64 = 1.5; // through one of those vias
const LAP: usize = 2; // cells that an outline reaches under what is cut out of it

/// Something pours keep `clr` away from, unless it is their own net's.
#[derive(Clone)]
pub struct Shape { pub net: u16, pub layers: u8, pub q: Vec<P>, pub clr: f64, pub kind: Kind }
#[derive(Clone, Copy, PartialEq)]
pub enum Kind { Smd, Hole, Contact, Track, Bar, Tap } // Bar: nothing but the net's own copper, not even in the outline
pub struct Flow { pub net: u16, pub amps: f64, pub weight: f64, pub a: P, pub b: P }
#[derive(Default)]
pub struct Input { pub nets: Vec<u16>, pub shapes: Vec<Shape>, pub flows: Vec<Flow> }
pub struct Outline { pub net: u16, pub l: usize, pub rank: usize, pub outer: Vec<P>, pub holes: Vec<Vec<P>> }

pub struct Pours {
    pub g: Grid,
    allow: Vec<u16>, // [cell + n * layer] 0 any, a net, or MULTI for none
    hard: Vec<bool>, // outlines stay out as well
    core: Vec<u16>,  // a net's own pads and contacts: always its own
    solid: Vec<bool>,
    hole: Vec<bool>, // [cell] a plated hole joins the layers
    want: Vec<bool>, // the other side of a track: for the reference plane
    pub lab: Vec<u16>,
    pub heat: Vec<f64>, // [cell + n * layer] watts lost
    guess: Vec<Vec<f64>>,
}

fn shape_d(p: P, q: &[P]) -> f64 { match q.len() { 1 => (p.0 - q[0].0).hypot(p.1 - q[0].1), 2 => seg_d(p, q[0], q[1]), _ => poly_d(p, q) } }

impl Pours {
    pub fn new(inp: &Input, outline: &[P], edge: f64) -> Pours {
        let bb = bbox(outline);
        let g = Grid { nx: ((bb.2 - bb.0) / H).round() as usize + 1, ny: ((bb.3 - bb.1) / H).round() as usize + 1, x0: bb.0, y0: bb.1, h: H };
        let n = g.n();
        let mut s = Pours { allow: vec![0; 2 * n], hard: vec![false; 2 * n], core: vec![0; 2 * n], solid: vec![false; 2 * n], hole: vec![false; n], want: vec![false; 2 * n],
            lab: vec![0; 2 * n], heat: vec![0.0; 2 * n], guess: vec![vec![0.0; 2 * n]; inp.flows.len()], g };
        for i in 0..n { if crate::rim_d(s.g.pos(i), outline) < edge { s.allow[i] = MULTI; s.allow[i + n] = MULTI } }
        for sh in &inp.shapes { s.block(sh) }
        // a net's own pads win over a neighbour's clearance only where they really are
        for sh in inp.shapes.iter().filter(|s| matches!(s.kind, Kind::Smd | Kind::Hole | Kind::Contact) && inp.nets.contains(&s.net)) {
            for l in 0..2 { if sh.layers & (1 << l) != 0 { for i in s.cells(&sh.q, H * 0.4) {
                let k = i + n * l;
                s.core[k] = sh.net; s.allow[k] = sh.net;
                if sh.kind != Kind::Contact { s.solid[k] = true }
                if sh.kind == Kind::Hole { s.hole[i] = true }
            } } }
        }
        s
    }
    fn cells(&self, q: &[P], r: f64) -> Vec<usize> {
        let b = bbox(q);
        let (a, z) = (self.g.at((b.0 - r - H, b.1 - r - H)), self.g.at((b.2 + r + H, b.3 + r + H)));
        let nx = self.g.nx;
        (a / nx..=z / nx).flat_map(|y| (a % nx..=z % nx).map(move |x| y * nx + x)).filter(|&i| shape_d(self.g.pos(i), q) <= r).collect()
    }
    fn block(&mut self, sh: &Shape) {
        let n = self.g.n();
        let net = if sh.net == 0 || sh.kind == Kind::Tap { MULTI } else { sh.net };
        for l in 0..2 { if sh.layers & (1 << l) != 0 { for i in self.cells(&sh.q, sh.clr) {
            let a = &mut self.allow[i + n * l];
            *a = if *a == 0 || *a == net { net } else { MULTI };
            if sh.kind == Kind::Bar { self.hard[i + n * l] = true }
        } } }
    }
    fn may(&self, k: usize, net: u16) -> bool { (self.allow[k] == 0 || self.allow[k] == net) && (self.core[k] == 0 || self.core[k] == net) }
    fn beside(&self, k: usize) -> impl Iterator<Item = usize> { let n = self.g.n(); let l = k / n; self.g.beside(k % n).map(move |j| j + l * n) }

    /// Nearest net first, round obstacles; then make sure that each net is in one piece.
    pub fn start(&mut self, inp: &Input) {
        let n = self.g.n();
        self.lab = self.core.clone();
        let mut q = BinaryHeap::new();
        for k in 0..2 * n { if self.core[k] != 0 {
            q.push(Reverse((0u32, k, self.core[k])));
            let o = (k + n) % (2 * n); // an SMD pad speaks for the other side as well: vias beside it will take it there
            if self.core[o] == 0 && self.may(o, self.core[k]) { q.push(Reverse((1, o, self.core[k]))) }
        } }
        let mut seen = vec![false; 2 * n];
        while let Some(Reverse((d, k, net))) = q.pop() {
            if seen[k] { continue }
            seen[k] = true; self.lab[k] = net;
            let x = (k % n) % self.g.nx;
            for j in self.beside(k) { if !seen[j] && self.may(j, net) { q.push(Reverse((d + 10, j, net))) } }
            for dy in [-1i64, 1] { for dx in [-1i64, 1] {
                let j = (k % n) as i64 + dx + dy * self.g.nx as i64;
                if (x as i64 + dx) < 0 || x as i64 + dx >= self.g.nx as i64 || j < 0 || j >= n as i64 { continue }
                let j = j as usize + k / n * n;
                if !seen[j] && self.may(j, net) { q.push(Reverse((d + 14, j, net))) }
            } }
        }
        for _ in 0..20 { if !self.bridge(inp) { break } }
        self.tidy();
    }
    /// Can a via join the layers here? Only with room for one.
    fn both(&self, i: usize) -> bool {
        let n = self.g.n(); let net = self.lab[i];
        if net == 0 || self.lab[i + n] != net { return false }
        self.hole[i] || (self.g.beside(i).count() == 4 && self.g.beside(i).all(|j| self.lab[j] == net && self.lab[j + n] == net) && !self.solid[i] && !self.solid[i + n])
    }
    /// Pieces of one net's copper: a number per cell.
    fn pieces(&self, net: u16) -> (Vec<u32>, u32) {
        let n = self.g.n();
        let mut c = vec![0u32; 2 * n];
        let mut m = 0;
        for s in 0..2 * n {
            if self.lab[s] != net || c[s] != 0 { continue }
            m += 1; c[s] = m;
            let mut st = vec![s];
            while let Some(k) = st.pop() {
                let o = (k + n) % (2 * n);
                let up = if c[o] == 0 && self.both(k % n) { Some(o) } else { None };
                for j in self.beside(k).chain(up) { if self.lab[j] == net && c[j] == 0 { c[j] = m; st.push(j) } }
            }
        }
        (c, m)
    }
    /// The piece that each net's pads are in, or None if they are in several.
    fn whole(&self, net: u16) -> Option<(Vec<u32>, u32)> {
        let (c, _) = self.pieces(net);
        let mut it = (0..c.len()).filter(|&k| self.core[k] == net).map(|k| c[k]);
        let a = it.next()?;
        it.all(|b| b == a).then_some((c, a))
    }
    /// Join up a net whose pads are in several pieces, through other nets' copper if need be. True if something changed.
    fn bridge(&mut self, inp: &Input) -> bool {
        let n = self.g.n();
        for &net in &inp.nets {
            let (c, _) = self.pieces(net);
            let Some(a) = (0..2 * n).find(|&k| self.core[k] == net).map(|k| c[k]) else { continue };
            if (0..2 * n).all(|k| self.core[k] != net || c[k] == a) { continue }
            let (mut dist, mut from) = (vec![u32::MAX; 2 * n], vec![usize::MAX; 2 * n]);
            let mut q = BinaryHeap::new();
            for k in 0..2 * n { if c[k] == a { dist[k] = 0; q.push(Reverse((0u32, k))) } }
            let mut end = None;
            while let Some(Reverse((d, k))) = q.pop() {
                if d > dist[k] { continue }
                if self.core[k] == net && c[k] != a { end = Some(k); break }
                let o = (k + n) % (2 * n);
                for (j, s) in self.beside(k).map(|j| (j, 0)).chain([(o, 40)]) {
                    if !self.may(j, net) { continue }
                    let e = d + s + if self.lab[j] == net { 1 } else { 6 };
                    if e < dist[j] { dist[j] = e; from[j] = k; q.push(Reverse((e, j))) }
                }
            }
            let Some(mut k) = end else { println!("POUR {net}: no way to join its pads"); continue };
            while k != usize::MAX { // a strip 2.5 mm wide where there is room
                for i in self.cells(&[self.g.pos(k % n)], 1.25) { let j = i + k / n * n; if self.may(j, net) { self.lab[j] = net } }
                k = from[k];
            }
            return true;
        }
        false
    }
    /// Copper that is not joined to its net's pads goes to whoever is beside it.
    fn tidy(&mut self) {
        let nets: Vec<u16> = { let mut v: Vec<u16> = self.lab.iter().copied().filter(|&x| x != 0).collect(); v.sort(); v.dedup(); v };
        for net in nets {
            let (c, _) = self.pieces(net);
            let keep: Vec<u32> = (0..c.len()).filter(|&k| self.core[k] == net).map(|k| c[k]).collect();
            for k in 0..c.len() { if self.lab[k] == net && !keep.contains(&c[k]) { self.lab[k] = 0 } }
        }
        loop {
            let new: Vec<(usize, u16)> = (0..self.lab.len()).filter(|&k| self.lab[k] == 0).filter_map(|k| self.beside(k).map(|j| self.lab[j]).find(|&x| x != 0 && self.may(k, x)).map(|x| (k, x))).collect();
            if new.is_empty() { break }
            for (k, x) in new { self.lab[k] = x }
        }
    }
    /// Work out where the current goes. Returns the watts lost in all, or None if a net is in pieces.
    fn solve(&mut self, inp: &Input, across: Option<&mut Vec<f64>>) -> Option<f64> {
        let n = self.g.n();
        for &net in &inp.nets { self.whole(net)?; }
        let stitch = barrel(ru().drill) * (H / PITCH).powi(2);
        let me = &*self;
        // each net by itself: (watts lost, where, amps between the layers, volts for next time)
        let one = |net: u16| -> Option<(f64, Vec<f64>, Vec<f64>, Vec<(usize, Vec<f64>)>)> {
            let (mut total, mut heat, mut cross, mut volts) = (0.0, vec![0.0; 2 * n], vec![0.0; n], vec![]);
            let both: Vec<bool> = (0..n).map(|i| me.lab[i] == net && me.both(i)).collect();
            let m = Mesh::new(&me.g, |l, i| me.lab[i + n * l] == net, |l, i| me.solid[i + n * l], |i| if !both[i] { 0.0 } else if me.hole[i] { 100.0 * barrel(ru().drill) } else { stitch });
            for (fi, f) in inp.flows.iter().enumerate().filter(|(_, f)| f.net == net) {
                let spot = |p: P| -> Vec<usize> { // the whole pad or contact that the point is in
                    let sh = inp.shapes.iter().find(|s| s.net == net && matches!(s.kind, Kind::Smd | Kind::Hole | Kind::Contact) && shape_d(p, &s.q) < 0.01).expect("a flow ends on a pad");
                    (0..2).filter(|l| sh.layers & (1 << l) != 0).flat_map(|l| me.cells(&sh.q, H * 0.4).into_iter().map(move |i| i + n * l)).filter(|&k| me.core[k] == net).collect()
                };
                let (a, b) = (spot(f.a), spot(f.b));
                let amps: Vec<(usize, f64)> = a.iter().map(|&k| (k, f.amps / a.len() as f64)).chain(b.iter().map(|&k| (k, -f.amps / b.len() as f64))).collect();
                let mut v = m.load(&me.guess[fi]);
                if m.solve(&amps, &mut v, 1e-5) > 1e-3 { return None }
                let mut w = vec![0.0; 2 * n];
                total += f.weight * m.loss(&v, &mut w);
                for (a, b) in heat.iter_mut().zip(w) { *a += f.weight * b }
                m.across(&v, n, &mut cross);
                let mut old = me.guess[fi].clone();
                m.store(&v, &mut old);
                volts.push((fi, old));
            }
            Some((total, heat, cross, volts))
        };
        let powered: Vec<u16> = inp.nets.iter().copied().filter(|n| inp.flows.iter().any(|f| f.net == *n)).collect();
        let done: Vec<_> = std::thread::scope(|s| { let one = &one; let h: Vec<_> = powered.iter().map(|&net| s.spawn(move || one(net))).collect(); h.into_iter().map(|h| h.join().unwrap()).collect() });
        let (mut total, mut heat, mut cross) = (0.0, vec![0.0; 2 * n], vec![0.0; n]);
        let mut volts = vec![];
        for d in done { let d = d?; total += d.0; for (a, b) in heat.iter_mut().zip(d.1) { *a += b } for (a, b) in cross.iter_mut().zip(d.2) { *a += b } volts.extend(d.3) }
        self.heat = heat;
        for (fi, v) in volts { self.guess[fi] = v }
        if let Some(c) = across { *c = cross }
        Some(total)
    }
    /// Mean of `v` over a net's cells within `r` cells.
    fn local(&self, v: &[f64], k: usize, r: i64) -> f64 {
        let (n, nx) = (self.g.n(), self.g.nx as i64);
        let (l, x, y) = (k / n, (k % n) as i64 % nx, (k % n) as i64 / nx);
        let (mut s, mut m) = (0.0, 0);
        for b in (y - r).max(0)..=(y + r).min(self.g.ny as i64 - 1) { for a in (x - r).max(0)..=(x + r).min(nx - 1) {
            let j = (b * nx + a) as usize + l * n;
            if self.lab[j] == self.lab[k] && !self.solid[j] { s += v[j]; m += 1 }
        } }
        if m == 0 { 0.0 } else { s / m as f64 }
    }
    /// Move the borders until the losses stop falling.
    pub fn improve(&mut self, inp: &Input, rounds: usize) {
        if inp.flows.is_empty() { return }
        let Some(mut best) = self.solve(inp, None) else { println!("pours: a net is in pieces"); return };
        let first = best;
        let mut keep = self.lab.clone();
        let powered: Vec<u16> = inp.nets.iter().copied().filter(|n| inp.flows.iter().any(|f| f.net == *n)).collect();
        let (mut stale, mut share) = (0, 0.5);
        for _ in 0..rounds {
            let cells: Vec<usize> = (0..self.lab.len()).filter(|&k| powered.contains(&self.lab[k])).collect();
            let mean = cells.iter().map(|&k| self.heat[k]).sum::<f64>() / cells.len() as f64;
            let mut moves: Vec<(f64, usize, u16)> = vec![];
            for k in 0..self.lab.len() {
                let own = self.lab[k];
                if own == 0 || self.core[k] != 0 { continue }
                let mut top: Option<(f64, u16)> = None;
                for j in self.beside(k) {
                    let o = self.lab[j];
                    if o == own || o == 0 || !self.may(k, o) { continue }
                    let worth = |s: &Self, c: usize| if powered.contains(&s.lab[c]) { s.local(&s.heat, c, 2) } else if s.want[k] { 0.6 * mean } else { 0.1 * mean };
                    let (mine, theirs) = (worth(self, k), worth(self, j));
                    if theirs > 1.1 * mine && top.map_or(true, |t| theirs - mine > t.0) { top = Some((theirs - mine, o)) }
                }
                if let Some((d, o)) = top { moves.push((d, k, o)) }
            }
            if moves.is_empty() { break }
            moves.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap().then(a.1.cmp(&b.1)));
            moves.truncate(((moves.len() as f64 * share) as usize).max(1));
            for (_, k, o) in moves { self.lab[k] = o }
            self.smooth(1, 1.0);
            self.tidy();
            // the plane's own copper has a worth too, so only a loss that grows for nothing counts against a round
            match self.solve(inp, None) {
                Some(w) if w < best * 0.9995 => { best = w; keep = self.lab.clone(); stale = 0 }
                Some(w) if w < best * 1.01 => { if self.wanted() > wanted(&keep, &self.want, &powered) { keep = self.lab.clone(); best = best.max(w) } stale += 1 }
                _ => { self.lab = keep.clone(); let _ = self.solve(inp, None); share *= 0.5; stale += 1 }
            }
            if stale > 12 || share < 0.02 { break }
        }
        self.lab = keep;
        let _ = self.solve(inp, None);
        println!("pours: {first:.3} W lost at the start (weighted), {best:.3} W now");
    }
    fn wanted(&self) -> usize { (0..self.lab.len()).filter(|&k| self.want[k] && self.lab[k] != 0 && self.heat[k] == 0.0).count() }
    /// Give each cell to the net that has most of the disc of radius r (mm) round it.
    fn smooth(&mut self, times: usize, r: f64) {
        let n = self.g.n();
        let nx = self.g.nx as i64;
        let c = (r / H).round() as i64;
        let disc: Vec<(i64, i64)> = (-c..=c).flat_map(|y| (-c..=c).map(move |x| (x, y))).filter(|(x, y)| x * x + y * y <= c * c).collect();
        for _ in 0..times {
            let old = self.lab.clone();
            for k in 0..2 * n {
                if old[k] == 0 || self.core[k] != 0 || self.beside(k).all(|j| old[j] == old[k]) && c < 2 { continue }
                let (l, x, y) = (k / n, (k % n) as i64 % nx, (k % n) as i64 / nx);
                let mut votes: Vec<(u16, usize)> = vec![];
                for (dx, dy) in &disc {
                    let (a, b) = (x + dx, y + dy);
                    if a < 0 || b < 0 || a >= nx || b >= self.g.ny as i64 { continue }
                    let o = old[(b * nx + a) as usize + l * n];
                    if o == 0 { continue }
                    match votes.iter_mut().find(|v| v.0 == o) { Some(v) => v.1 += 1, None => votes.push((o, 1)) }
                }
                let mine = votes.iter().find(|v| v.0 == old[k]).map_or(0, |v| v.1);
                if let Some(&(o, _)) = votes.iter().filter(|v| v.1 > mine && self.may(k, v.0)).max_by_key(|v| (v.1, Reverse(v.0))) { self.lab[k] = o }
            }
        }
    }
    /// Points well inside a net's copper where one of its tracks may end.
    pub fn landings(&self, net: u16) -> Vec<(usize, P)> {
        let n = self.g.n();
        let whole = |k: usize| self.lab[k] == net && self.beside(k).count() == 4;
        (0..2 * n).filter(|&k| { let i = k % n; i % self.g.nx % 2 == 0 && i / self.g.nx % 2 == 0 && whole(k) && self.beside(k).all(|j| whole(j) && self.beside(j).all(|m| self.lab[m] == net)) }).map(|k| (k / n, self.g.pos(k % n))).collect()
    }
    /// The routes are in: keep off them, and where a net without current could shield a track from behind, say so.
    pub fn tracks(&mut self, inp: &Input, tr: &[Shape], ends: &[(u16, usize, P)]) {
        let n = self.g.n();
        for sh in tr { self.block(sh) }
        for sh in tr.iter().filter(|s| s.q.len() == 2 && s.layers != 3) {
            let l = 2 - sh.layers as usize; // the other side
            for i in self.cells(&sh.q, 1.5) { self.want[i + n * l] = true }
        }
        for &(net, l, p) in ends { let k = self.g.at(p) + n * l; if inp.nets.contains(&net) && self.may(k, net) { self.core[k] = net } }
        for k in 0..2 * n { let x = self.lab[k]; if x != 0 && !self.may(k, x) { self.lab[k] = 0 } if self.core[k] != 0 { self.lab[k] = self.core[k] } }
        for _ in 0..20 { if !self.bridge(inp) { break } }
        self.tidy();
    }
    /// Last smoothing, as much as keeps every net in one piece.
    pub fn finish(&mut self, inp: &Input) {
        let was = self.lab.clone();
        for r in [2.0, 1.5, 1.0] {
            self.smooth(3, r); self.tidy();
            if self.solve(inp, None).is_some() { return }
            self.lab = was.clone();
        }
    }
    /// Stitching vias: a regular pattern, and closer ones where the current has to change layer. `free(p, net)` has the last word.
    pub fn stitch(&mut self, inp: &Input, mut free: impl FnMut(P, u16) -> bool) -> Vec<(u16, P)> {
        let n = self.g.n();
        let mut cross = vec![0.0; n];
        let _ = self.solve(inp, Some(&mut cross));
        let mut out: Vec<(u16, P)> = vec![];
        let far = |out: &[(u16, P)], p: P, d: f64| out.iter().all(|(_, q)| (p.0 - q.0).hypot(p.1 - q.1) >= d - 1e-6);
        for &net in &inp.nets {
            let mut c: Vec<(f64, usize)> = (0..n).filter(|&i| self.lab[i] == net && self.both(i) && !self.hole[i]).map(|i| (cross[i], i)).collect();
            if c.is_empty() { continue }
            c.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap().then(a.1.cmp(&b.1)));
            for sh in inp.shapes.iter().filter(|s| s.net == net && s.kind == Kind::Smd) {
                let amps = inp.flows.iter().filter(|f| f.net == net && (shape_d(f.a, &sh.q) < 0.01 || shape_d(f.b, &sh.q) < 0.01)).map(|f| f.amps).fold(0.0, f64::max);
                let mut left = (amps / AMPS).ceil() as usize;
                for &(_, i) in &c {
                    let p = self.g.pos(i);
                    if left > 0 && shape_d(p, &sh.q) < 5.0 && far(&out, p, NEAR) && free(p, net) { out.push((net, p)); left -= 1 }
                }
            }
        }
        let step = (PITCH / H) as usize;
        for y in (step / 2..self.g.ny).step_by(step) { for x in (step / 2..self.g.nx).step_by(step) {
            let i = y * self.g.nx + x;
            let net = self.lab[i];
            if net == 0 || !inp.nets.contains(&net) || !self.both(i) { continue }
            if (x / step + y / step) % 2 == 1 && !inp.flows.iter().any(|f| f.net == net) { continue }
            let p = self.g.pos(i);
            if self.cells(&[p], 1.3).iter().any(|&j| [j, j + n].iter().any(|&k| self.lab[k] != net && self.lab[k] != 0)) { continue } // straightening may move the border
            if far(&out, p, 0.7 * PITCH) && free(p, net) { out.push((net, p)) }
        } }
        out
    }
    /// Zone outlines. The smaller a net's copper, the higher its rank; lower ones reach a little under the higher ones,
    /// and KiCad cuts them back, so the border is always one line plus a clearance.
    pub fn outlines(&self, inp: &Input) -> Vec<Outline> {
        let n = self.g.n();
        let mut order: Vec<(usize, u16)> = inp.nets.iter().map(|&x| (self.lab.iter().filter(|&&l| l == x).count(), x)).collect();
        order.sort_by(|a, b| b.cmp(a));
        let rank = |x: u16| order.iter().position(|o| o.1 == x).unwrap();
        let mut out = vec![];
        for l in 0..2 { for &(_, net) in &order {
            let mut on: Vec<bool> = (0..n).map(|i| self.lab[i + l * n] == net).collect();
            if !on.contains(&true) { continue }
            let open: Vec<bool> = (0..n).map(|i| { let k = i + l * n; let o = self.lab[k]; o == net || (!self.hard[k] || self.allow[k] == net) && (o == 0 || rank(o) > rank(net)) }).collect();
            for _ in 0..LAP { let was = on.clone(); for i in 0..n { if !was[i] && open[i] && self.g.beside(i).any(|j| was[j]) { on[i] = true } } }
            // gaps with nothing in them but other nets' pads and tracks are KiCad's to cut out
            let mut seen = on.clone();
            for s in 0..n {
                if seen[s] { continue }
                let (mut st, mut all) = (vec![s], vec![]);
                seen[s] = true;
                while let Some(i) = st.pop() { all.push(i); for j in self.g.beside(i) { if !seen[j] { seen[j] = true; st.push(j) } } }
                if all.iter().all(|&i| open[i] && self.g.beside(i).count() == 4) { for i in all { on[i] = true } }
            }
            let bars: Vec<&Shape> = inp.shapes.iter().filter(|s| s.kind == Kind::Bar && s.net != net && s.layers & (1 << l) != 0).collect();
            let mut loops = trace(&self.g, &on);
            // the cells only roughly follow what they must stay out of: put the outline right on its edge
            for p in loops.iter_mut().flatten() { for s in &bars { if crate::rim_d(*p, &s.q).abs() < 0.8 * H { *p = nearest(*p, &s.q) } } }
            let clear = |a: P, b: P| { let m = ((a.0 - b.0).hypot(a.1 - b.1) / 0.2).ceil().max(1.0); (0..=m as usize).all(|i| { let t = i as f64 / m; let p = (a.0 + t * (b.0 - a.0), a.1 + t * (b.1 - a.1)); bars.iter().all(|s| crate::rim_d(p, &s.q) < 0.06) }) };
            let (outer, holes): (Vec<_>, Vec<_>) = loops.drain(..).partition(|q| area(q) > 0.0);
            let mut group: Vec<Outline> = outer.into_iter().filter(|q| area(q) > 2.0).map(|q| Outline { net, l, rank: rank(net), outer: q, holes: vec![] }).collect();
            for h in holes { if let Some(o) = group.iter_mut().filter(|o| poly_d(h[0], &o.outer) == 0.0).min_by(|a, b| area(&a.outer).partial_cmp(&area(&b.outer)).unwrap()) { o.holes.push(h) } }
            for o in group.iter_mut() { o.outer = simple(&o.outer, &clear); o.holes = o.holes.iter().map(|h| simple(h, &clear)).filter(|h| h.len() > 2).collect() }
            out.extend(group);
        } }
        out
    }
}
fn wanted(lab: &[u16], want: &[bool], powered: &[u16]) -> usize { (0..lab.len()).filter(|&k| want[k] && lab[k] != 0 && !powered.contains(&lab[k])).count() }
fn area(q: &[P]) -> f64 { (0..q.len()).map(|i| { let (a, b) = (q[i], q[(i + 1) % q.len()]); a.0 * b.1 - b.0 * a.1 }).sum::<f64>() / 2.0 }
/// Closed borders of the marked cells, with the copper on the right hand (in y-down coordinates): outer ones have a positive area.
fn trace(g: &Grid, on: &[bool]) -> Vec<Vec<P>> {
    let (nx, ny) = (g.nx as i64, g.ny as i64);
    let is = |x: i64, y: i64| x >= 0 && y >= 0 && x < nx && y < ny && on[(y * nx + x) as usize];
    let mut edges: std::collections::BTreeMap<(i64, i64), Vec<(i64, i64)>> = Default::default();
    for y in 0..ny { for x in 0..nx { if is(x, y) {
        if !is(x, y - 1) { edges.entry((x, y)).or_default().push((x + 1, y)) }
        if !is(x + 1, y) { edges.entry((x + 1, y)).or_default().push((x + 1, y + 1)) }
        if !is(x, y + 1) { edges.entry((x + 1, y + 1)).or_default().push((x, y + 1)) }
        if !is(x - 1, y) { edges.entry((x, y + 1)).or_default().push((x, y)) }
    } } }
    let mut out = vec![];
    while let Some((&s, _)) = edges.iter().next() {
        let (mut q, mut at, mut dir) = (vec![], s, (0, 0));
        loop {
            let Some(v) = edges.get_mut(&at) else { break };
            // where two corners touch, turn towards the copper, so that the two stay apart
            let right = (-dir.1, dir.0);
            let k = v.iter().position(|e| (e.0 - at.0, e.1 - at.1) == right).unwrap_or(0);
            let to = v.swap_remove(k);
            if v.is_empty() { edges.remove(&at); }
            q.push(at);
            dir = (to.0 - at.0, to.1 - at.1); at = to;
            if at == s { break }
        }
        // past the board's edge, so that straightening never bares it: KiCad cuts the pour off at the edge clearance
        let edge = |v: i64, n: i64, o: f64| if v == 0 { o - 1.0 } else if v == n { o + (n - 1) as f64 * g.h + 1.0 } else { o + (v as f64 - 0.5) * g.h };
        out.push(q.iter().map(|&(x, y)| (edge(x, nx, g.x0), edge(y, ny, g.y0))).collect());
    }
    out
}
fn nearest(p: P, q: &[P]) -> P {
    let mut best = (f64::MAX, p);
    for i in 0..q.len() {
        let (a, b) = (q[i], q[(i + 1) % q.len()]);
        let (dx, dy) = (b.0 - a.0, b.1 - a.1);
        let t = (((p.0 - a.0) * dx + (p.1 - a.1) * dy) / (dx * dx + dy * dy).max(1e-12)).clamp(0.0, 1.0);
        let c = (a.0 + t * dx, a.1 + t * dy);
        let d = (c.0 - p.0).hypot(c.1 - p.1);
        if d < best.0 { best = (d, c) }
    }
    best.1
}
/// Fewer corners: Douglas-Peucker, on both halves of the loop. A side may be straightened as far as it is `clear`.
fn simple(q: &[P], clear: &dyn Fn(P, P) -> bool) -> Vec<P> {
    fn half(q: &[P], clear: &dyn Fn(P, P) -> bool, out: &mut Vec<P>) {
        let (a, b) = (q[0], q[q.len() - 1]);
        let far = (1..q.len() - 1).map(|i| (i, seg_d(q[i], a, b))).max_by(|x, y| x.1.partial_cmp(&y.1).unwrap());
        match far { Some((i, d)) if d > 1.5 * H || !clear(a, b) => { half(&q[..=i], clear, out); half(&q[i..], clear, out) } _ => out.push(a) }
    }
    let c = bbox(q);
    // start from the corner nearest the box's own corner, a point that a smoother outline would keep as well
    let s = (0..q.len()).min_by(|&i, &j| { let f = |p: P| (p.0 - c.0) + (p.1 - c.1); f(q[i]).partial_cmp(&f(q[j])).unwrap() }).unwrap();
    let r: Vec<P> = (0..=q.len()).map(|i| q[(s + i) % q.len()]).collect();
    let m = (0..r.len()).max_by(|&i, &j| { let f = |p: P| (p.0 - r[0].0).hypot(p.1 - r[0].1); f(r[i]).partial_cmp(&f(r[j])).unwrap() }).unwrap();
    let mut out = vec![];
    if m == 0 { return out }
    half(&r[..=m], clear, &mut out); half(&r[m..], clear, &mut out);
    out
}
/// Clearances that a track or via asks of a pour.
pub fn route_shape(net: u16, layers: u8, q: Vec<P>, hw: f64) -> Shape { Shape { net, layers, q, clr: hw + ru().pour_clr, kind: Kind::Track } }
