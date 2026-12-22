//! Small two-layer grid router: `router problem.txt routes.txt`. The problem file is described in ../README.md.
//!
//! Rip-up and reroute with negotiated congestion (PathFinder), and the house rules built in:
//! - tracks bend by 45 degrees at most, so there are no right angles or acute corners;
//! - a net is joined pad to pad (or at a via), never in the middle of a track, so there are no T junctions;
//! - a via never sits in or against an SMD pad;
//! - every signal via gets a GND via beside it, reserved while routing;
//! - connectors' shells, pegs, screw heads and other nets' pours are kept clear.
//! - a net tie's sense pads are reached by tracks only, never by a pour.
//! Boards without planes can have their power copper drawn too: see pour.rs.
//! Deterministic: same input, same output.
mod pour;
mod sheet;
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::fmt::Write as _;
use std::sync::OnceLock;

const G: f64 = 0.1; // grid, mm
const BEND: u32 = 800; // price of a 45 degree turn when polishing: 0.8 mm of track
const HOME: f64 = 0.8; // around a net's own pads its connections may meet
const MULTI: u16 = u16::MAX;
/// Design rules. The defaults are crustose's; `RULE name value` lines in the problem file change them.
struct Rules {
    clr: f64,      // `clearance`: copper to copper (crustose's board rule is 0.1, JLC's is 0.09)
    vr: f64,       // `via`: via radius
    drill: f64,    // `drill`: a via's (only the pours' resistance depends on it)
    hole: f64,     // `hole`: hole centre to hole centre, any net (0.3 mm drills, 0.25 mm between them)
    via_pad: f64,  // `via_pad`: via centre to any SMD pad's edge
    npth: f64,     // `npth`: copper to an unplated hole's edge
    edge: [f64; 2], // `edge_f`, `edge_b`: track edge to board edge: crustose's back keeps room for the edge stitching
    margin: f64,   // `margin`: how far outside its terminals' bounding box a route may go
    pair: bool,    // `pair`: a GND via beside every signal via (0 on a board without planes)
    pour_clr: f64, // `pour`: pour to anything of another net
    hw: Vec<f64>,  // object classes by half-width, thinnest first; the last is a via
}
static RULES: OnceLock<Rules> = OnceLock::new();
fn ru() -> &'static Rules { RULES.get().expect("rules are set first") }
fn nc() -> usize { ru().hw.len() }
impl Rules {
    fn read(txt: &str) -> Rules {
        let mut r = Rules { clr: 0.19, vr: 0.2, drill: 0.3, hole: 0.55, via_pad: 0.32, npth: 0.45, edge: [0.8, 1.7], margin: 12.0, pair: true, pour_clr: 0.21, hw: vec![] };
        let mut widths: Vec<f64> = vec![];
        for l in txt.lines() {
            let w: Vec<&str> = l.split_whitespace().collect();
            match w.first() {
                Some(&"RULE") => {
                    let v: f64 = w[2].parse().unwrap();
                    match w[1] {
                        "clearance" => r.clr = v, "via" => r.vr = v, "drill" => r.drill = v, "hole" => r.hole = v, "via_pad" => r.via_pad = v, "npth" => r.npth = v,
                        "edge_f" => r.edge[0] = v, "edge_b" => r.edge[1] = v, "margin" => r.margin = v, "pair" => r.pair = v != 0.0, "pour" => r.pour_clr = v,
                        _ => panic!("unknown rule: {l}"),
                    }
                }
                Some(&"NET") | Some(&"FAN") => widths.push(w[2].parse().unwrap()),
                _ => {}
            }
        }
        widths.sort_by(|a, b| a.partial_cmp(b).unwrap());
        widths.dedup();
        r.hw = widths.iter().map(|w| w / 2.0).chain([r.vr]).collect();
        r
    }
}
const DX: [i32; 8] = [1, 1, 0, -1, -1, -1, 0, 1];
const DY: [i32; 8] = [0, 1, 1, 1, 0, -1, -1, -1];
const FRESH: usize = 8; // direction state right after a start or a layer change
const PAIR: [(i32, i32); 8] = [(7, 0), (-7, 0), (0, 7), (0, -7), (5, 5), (-5, 5), (5, -5), (-5, -5)];

type P = (f64, f64);

struct Grid { nx: usize, ny: usize, x0: f64, y0: f64 }
impl Grid {
    fn idx(&self, x: i32, y: i32) -> usize { y as usize * self.nx + x as usize }
    fn cell(&self, p: P) -> (i32, i32) { (((p.0 - self.x0) / G).round() as i32, ((p.1 - self.y0) / G).round() as i32) }
    fn pos(&self, c: (i32, i32)) -> P { (self.x0 + c.0 as f64 * G, self.y0 + c.1 as f64 * G) }
    /// Cells whose centre is within r of the shape given by a distance function and bounding box.
    fn each(&self, bb: (f64, f64, f64, f64), r: f64, d: impl Fn(P) -> f64, mut f: impl FnMut(usize)) {
        let (a, b) = (self.cell((bb.0 - r, bb.1 - r)), self.cell((bb.2 + r, bb.3 + r)));
        for y in (a.1 - 1).max(0)..=(b.1 + 1).min(self.ny as i32 - 1) {
            for x in (a.0 - 1).max(0)..=(b.0 + 1).min(self.nx as i32 - 1) {
                if d(self.pos((x, y))) < r - 1e-6 { f(self.idx(x, y)) }
            }
        }
    }
}
fn seg_d(p: P, a: P, b: P) -> f64 {
    let (dx, dy) = (b.0 - a.0, b.1 - a.1);
    let l = dx * dx + dy * dy;
    let t = if l == 0.0 { 0.0 } else { (((p.0 - a.0) * dx + (p.1 - a.1) * dy) / l).clamp(0.0, 1.0) };
    (p.0 - a.0 - t * dx).hypot(p.1 - a.1 - t * dy)
}
fn poly_d(p: P, q: &[P]) -> f64 {
    let (mut ins, mut d) = (false, f64::MAX);
    for i in 0..q.len() {
        let (a, b) = (q[i], q[(i + 1) % q.len()]);
        if (a.1 > p.1) != (b.1 > p.1) && p.0 < (b.0 - a.0) * (p.1 - a.1) / (b.1 - a.1) + a.0 { ins = !ins }
        d = d.min(seg_d(p, a, b));
    }
    if ins { 0.0 } else { d }
}
/// Distance to a polygon's border, negative outside it.
fn rim_d(p: P, q: &[P]) -> f64 {
    let d = (0..q.len()).map(|i| seg_d(p, q[i], q[(i + 1) % q.len()])).fold(f64::MAX, f64::min);
    if poly_d(p, q) == 0.0 { d } else { -d }
}
fn bbox(q: &[P]) -> (f64, f64, f64, f64) {
    q.iter().fold((f64::MAX, f64::MAX, f64::MIN, f64::MIN), |b, p| (b.0.min(p.0), b.1.min(p.1), b.2.max(p.0), b.3.max(p.1)))
}

#[derive(Clone)]
struct Seg { l: usize, a: P, b: P }
#[derive(Clone, Default)]
struct Route { w: f64, segs: Vec<Seg>, vias: Vec<P>, gnd: Vec<P> }

struct Term { comp: usize, layers: u8, p: P }
struct Net { id: u16, w: f64, name: String, terms: Vec<Term>, fan: bool, land: Option<usize> } // land: the component that is the net's own pour

struct Board {
    g: Grid,
    gnd: u16,
    own: Vec<Vec<u16>>,   // [class + nc() * layer]: 0 free, a net id, or MULTI: the only net allowed here
    novia: Vec<bool>,     // no via of any net
    near_gnd: Vec<bool>,  // an existing GND via or hole is close enough to serve as the pair
    occ: Vec<Vec<u16>>,   // [class + nc() * layer]: how many routed objects an object here would clash with
    occ_hole: Vec<u16>,
    hist: Vec<Vec<f32>>,  // [layer]
    hist_via: Vec<f32>,
    toll: Vec<Vec<f32>>,  // [layer]: extra price of a track here for the current it would cut off; empty without pours
}
impl Board {
    fn claim(own: &mut u16, net: u16) { *own = if *own == 0 || *own == net { net } else { MULTI } }
    fn stamp_static(&mut self, l: usize, net: u16, bb: (f64, f64, f64, f64), r0: f64, clr: f64, d: impl Fn(P) -> f64) {
        for c in 0..nc() {
            let own = &mut self.own[c + nc() * l];
            self.g.each(bb, r0 + clr + ru().hw[c], &d, |i| Self::claim(&mut own[i], if net == 0 { MULTI } else { net }));
        }
    }
    /// Add (+1) or remove (-1) a route's footprint from the occupancy maps.
    fn stamp(&mut self, r: &Route, hw: f64, fan: bool, add: bool) {
        let g = &self.g;
        let f = |v: &mut u16| *v = if add { *v + 1 } else { *v - 1 };
        for s in &r.segs {
            let bb = bbox(&[s.a, s.b]);
            for c in 0..nc() { let o = &mut self.occ[c + nc() * s.l]; g.each(bb, hw + ru().clr + ru().hw[c], |p| seg_d(p, s.a, s.b), |i| f(&mut o[i])); }
        }
        let _ = fan;
        for &v in r.vias.iter().chain(&r.gnd) {
            let bb = bbox(&[v]);
            for l in 0..2 { for c in 0..nc() { let o = &mut self.occ[c + nc() * l]; g.each(bb, ru().vr + ru().clr + ru().hw[c], |p| seg_d(p, v, v), |i| f(&mut o[i])); } }
            let o = &mut self.occ_hole; g.each(bb, ru().hole, |p| seg_d(p, v, v), |i| f(&mut o[i]));
        }
    }
}

fn class(w: f64) -> usize { ru().hw[..nc() - 1].iter().position(|h| w / 2.0 <= h + 1e-9).expect("a width from the problem file") }

struct Search { g: Vec<u32>, from: Vec<u8>, epoch: Vec<u16>, now: u16 }

struct Ctx<'a> { bend: u32, b: &'a Board, net: u16, cls: usize, pres: f64, fan: bool, home: Vec<P>, kin: Vec<&'a Route> }
impl Ctx<'_> {
    /// Occupancy that is only this net's other connections meeting on a shared pad.
    fn kin_at_home(&self, l: usize, i: usize) -> u16 {
        let p = self.b.g.pos(((i % self.b.g.nx) as i32, (i / self.b.g.nx) as i32));
        if !self.home.iter().any(|h| (p.0 - h.0).hypot(p.1 - h.1) < HOME) { return 0 }
        self.kin.iter().map(|r| covers(r, l, p, ru().hw[self.cls])).sum()
    }
    /// Cost multiplier of a track cell, or None where it is not allowed.
    fn cell(&self, l: usize, i: usize) -> Option<f64> {
        let k = self.cls + nc() * l;
        let own = self.b.own[k][i];
        if own != 0 && own != self.net { return None }
        let mut c = 1.0 + self.b.hist[l][i] as f64 + self.b.toll.get(l).map_or(0.0, |t| t[i] as f64);
        let mut o = self.b.occ[k][i];
        if o > 0 { o -= self.kin_at_home(l, i).min(o) }
        if o > 0 { c *= 1.0 + self.pres * o as f64 }
        Some(c)
    }
    fn via_spot(&self, i: usize, net: u16) -> Option<f64> {
        if self.b.novia[i] { return None }
        let mut c = 1.0 + self.b.hist_via[i] as f64;
        for l in 0..2 {
            let own = self.b.own[nc() - 1 + nc() * l][i];
            if own != 0 && own != net { return None }
            c += self.pres * self.b.occ[nc() - 1 + nc() * l][i] as f64;
        }
        Some(c + self.pres * self.b.occ_hole[i] as f64)
    }
    /// Cost of a via here and the GND via that goes with it.
    fn via(&self, x: i32, y: i32) -> Option<(f64, Option<(i32, i32)>)> {
        let g = &self.b.g;
        let i = g.idx(x, y);
        let c = self.via_spot(i, self.net)?;
        if self.fan || !ru().pair || self.b.near_gnd[i] { return Some((c, None)) }
        let mut best: Option<(f64, (i32, i32))> = None;
        for (dx, dy) in PAIR {
            let (px, py) = (x + dx, y + dy);
            if px < 0 || py < 0 || px >= g.nx as i32 || py >= g.ny as i32 { continue }
            if let Some(k) = self.via_spot(g.idx(px, py), self.b.gnd) { if best.map_or(true, |b| k < b.0 - 1e-9) { best = Some((k, (px, py))) } }
        }
        best.map(|(k, p)| (c + k, Some(p)))
    }
}

/// A* over (cell, layer, direction). `goal` holds target cells with a layer mask; for a fan-out any via is the goal.
fn route(cx: &Ctx, s: &mut Search, starts: &[(i32, i32, u8)], goals: &[(i32, i32, u8)]) -> Option<Route> {
    let g = &cx.b.g;
    let n = g.nx * g.ny;
    s.now = s.now.wrapping_add(1);
    if s.now == 0 { s.epoch.fill(0); s.now = 1 }
    let st = |i: usize, l: usize, d: usize| (i + n * l) * 9 + d;
    let h = |x: i32, y: i32| -> u32 {
        if cx.fan { return 0 }
        goals.iter().map(|&(gx, gy, _)| { let (dx, dy) = ((gx - x).abs(), (gy - y).abs()); 100 * (dx.max(dy) - dx.min(dy)) + 141 * dx.min(dy) }).min().unwrap() as u32
    };
    // stay within a margin of the terminals
    let xs = || starts.iter().chain(goals).map(|t| t.0); let ys = || starts.iter().chain(goals).map(|t| t.1);
    let m = (ru().margin / G) as i32;
    let (wx0, wx1, wy0, wy1) = ((xs().min()? - m).max(0), (xs().max()? + m).min(g.nx as i32 - 1), (ys().min()? - m).max(0), (ys().max()? + m).min(g.ny as i32 - 1));
    let mut q = BinaryHeap::new();
    let relax = |s: &mut Search, q: &mut BinaryHeap<_>, k: usize, c: u32, from: u8, hh: u32| {
        if s.epoch[k] != s.now || c < s.g[k] { s.epoch[k] = s.now; s.g[k] = c; s.from[k] = from; q.push(Reverse((c + hh, k))) }
    };
    for &(x, y, m) in starts { for l in 0..2 { if m & (1 << l) != 0 { relax(s, &mut q, st(g.idx(x, y), l, FRESH), 0, 255, h(x, y)) } } }
    let mut end = None;
    while let Some(Reverse((f, k))) = q.pop() {
        let (d, i, l) = (k % 9, k / 9 % n, k / 9 / n);
        let (x, y) = ((i % g.nx) as i32, (i / g.nx) as i32);
        let c = s.g[k];
        if f > c + h(x, y) { continue }
        if cx.fan { if s.from[k] >= 100 && s.from[k] < 200 { end = Some(k); break } }
        else if goals.iter().any(|&(gx, gy, m)| (gx, gy) == (x, y) && m & (1 << l) != 0) { end = Some(k); break }
        for nd in 0..8 {
            let turn = if d == FRESH { 0 } else { let t = (nd as i32 - d as i32).rem_euclid(8); t.min(8 - t) };
            if turn > 1 { continue }
            let (nx, ny) = (x + DX[nd], y + DY[nd]);
            if nx < wx0 || ny < wy0 || nx > wx1 || ny > wy1 { continue }
            let j = g.idx(nx, ny);
            let Some(m) = cx.cell(l, j) else { continue };
            let step: f64 = if nd % 2 == 0 { 100.0 } else { 141.5 };
            relax(s, &mut q, st(j, l, nd), c + (step * m) as u32 + if turn == 1 { cx.bend } else { 0 }, d as u8, h(nx, ny));
        }
        if d != FRESH {
            if let Some((v, _)) = cx.via(x, y) {
                let base = if cx.fan { 200.0 } else { 6000.0 };
                relax(s, &mut q, st(i, 1 - l, FRESH), c + (base * v) as u32, 100 + d as u8, h(x, y));
            }
        }
    }
    // walk back
    let mut k = end?;
    let mut r = Route::default();
    let mut pts: Vec<(usize, (i32, i32))> = vec![];
    loop {
        let (d, i, l) = (k % 9, k / 9 % n, k / 9 / n);
        let (x, y) = ((i % g.nx) as i32, (i / g.nx) as i32);
        pts.push((l, (x, y)));
        let from = s.from[k];
        if from == 255 { break }
        if from >= 100 {
            r.vias.push(g.pos((x, y)));
            k = st(i, 1 - l, from as usize - 100);
        } else { k = st(g.idx(x - DX[d], y - DY[d]), l, from as usize); }
    }
    pts.reverse();
    // merge collinear runs
    let mut i = 0;
    while i + 1 < pts.len() {
        if pts[i].0 != pts[i + 1].0 { i += 1; continue }
        let dir = |a: usize| (pts[a + 1].1 .0 - pts[a].1 .0, pts[a + 1].1 .1 - pts[a].1 .1);
        let mut j = i + 1;
        while j + 1 < pts.len() && pts[j + 1].0 == pts[j].0 && dir(j) == dir(i) { j += 1 }
        r.segs.push(Seg { l: pts[i].0, a: g.pos(pts[i].1), b: g.pos(pts[j].1) });
        i = j;
    }
    // each via's GND partner: the cheapest spot that this route's own copper leaves free
    for &v in &r.vias.clone() {
        let (x, y) = g.cell(v);
        if cx.fan || !ru().pair || cx.b.near_gnd[g.idx(x, y)] { continue }
        let mut c: Vec<(f64, P)> = PAIR.iter().filter_map(|(dx, dy)| cx.via_spot(g.idx(x + dx, y + dy), cx.b.gnd).map(|k| (k, g.pos((x + dx, y + dy))))).collect();
        c.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
        let free = |p: P| r.segs.iter().all(|s| seg_d(p, s.a, s.b) > ru().vr + ru().clr + ru().hw[cx.cls] - 1e-6) && r.vias.iter().chain(&r.gnd).all(|w| (p.0 - w.0).hypot(p.1 - w.1) > ru().hole);
        if let Some(&(_, p)) = c.iter().find(|q| free(q.1)) { r.gnd.push(p) }
    }
    Some(r)
}

struct Conn { net: usize, route: Route }

/// Route every connection of net `ni` (whose old routes are already removed), stamping each as it goes.
fn connect(b: &mut Board, s: &mut Search, nets: &[Net], done: &mut [Vec<Conn>], ni: usize, pres: f64, bend: u32) -> bool {
    let net = &nets[ni];
    let mut comp: Vec<usize> = net.terms.iter().map(|t| t.comp).collect();
    loop {
        // grow from the first component to whichever is nearest
        let c0 = comp[0];
        if !net.fan && comp.iter().all(|&c| c == c0) { break }
        let pick = |want: bool| -> Vec<(i32, i32, u8)> { net.terms.iter().zip(&comp).filter(|(_, &c)| (c == c0) == want).map(|(t, _)| { let c = b.g.cell(t.p); (c.0, c.1, t.layers) }).collect() };
        let home = net.terms.iter().map(|t| t.p).collect();
        let kin = family(nets, done, ni).into_iter().map(|c| &c.route).collect();
        let cx = Ctx { b: &*b, net: net.id, cls: class(net.w), pres, bend, fan: net.fan, home, kin };
        let Some(mut r) = route(&cx, s, &pick(true), &pick(false)) else { println!("NO ROUTE {} (net {})", net.name, net.id); return false };
        // which component did it reach?
        let mut hit = None;
        for (ti, t) in net.terms.iter().enumerate() {
            let c = b.g.pos(b.g.cell(t.p));
            for sg in r.segs.iter() { for e in [sg.a, sg.b] { if e == c && t.layers & (1 << sg.l) != 0 { if comp[ti] != c0 { hit = Some(comp[ti]) } } } }
        }
        // or did it get there by a via, with no track on that side?
        if hit.is_none() { for v in &r.vias { for (ti, t) in net.terms.iter().enumerate() { if b.g.pos(b.g.cell(t.p)) == *v && comp[ti] != c0 { hit = Some(comp[ti]) } } } }
        r.w = net.w;
        r.segs.retain(|s| s.a != s.b);
        b.stamp(&r, net.w / 2.0, net.fan, true);
        done[ni].push(Conn { net: ni, route: r });
        if net.fan { break }
        let h = hit.expect("route ends on a terminal");
        for c in comp.iter_mut() { if *c == h { *c = c0 } }
    }
    true
}
/// What a set of routes costs, in mm: length, bends and vias.
fn price(cs: &[Conn]) -> f64 {
    cs.iter().map(|c| {
        let r = &c.route;
        let len: f64 = r.segs.iter().map(|s| (s.a.0 - s.b.0).hypot(s.a.1 - s.b.1)).sum();
        len + r.segs.len() as f64 * BEND as f64 / 1000.0 + r.vias.len() as f64 * 6.0
    }).sum()
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a[1] == "measure" { std::process::exit(!sheet::measure(&a[2]) as i32) }
    let txt = std::fs::read_to_string(&a[1]).expect("problem file");
    let nums = |v: &[&str]| -> Vec<P> { let f: Vec<f64> = v.iter().map(|s| s.parse().unwrap()).collect(); f.chunks(2).map(|c| (c[0], c[1])).collect() };
    let _ = RULES.set(Rules::read(&txt));
    let mut b: Option<Board> = None;
    let mut nets: Vec<Net> = vec![];
    let mut inp = pour::Input::default();
    let mut outline: Vec<P> = vec![];
    for line in txt.lines() {
        let w: Vec<&str> = line.split_whitespace().collect();
        if w[0] == "RULE" { continue }
        let net = |s: &str| s.parse::<u16>().unwrap();
        if w[0] == "BOARD" {
            let f: Vec<f64> = w[1..5].iter().map(|s| s.parse().unwrap()).collect();
            let (nx, ny) = (((f[2] - f[0]) / G).round() as usize + 1, ((f[3] - f[1]) / G).round() as usize + 1);
            let n = nx * ny;
            let mut bd = Board {
                g: Grid { nx, ny, x0: f[0], y0: f[1] }, gnd: net(w[5]), own: vec![vec![0; n]; 2 * nc()], novia: vec![false; n], near_gnd: vec![false; n],
                occ: vec![vec![0; n]; 2 * nc()], occ_hole: vec![0; n], hist: vec![vec![0.0; n]; 2], hist_via: vec![0.0; n], toll: vec![],
            };
            for y in 0..ny { for x in 0..nx {
                let d = x.min(nx - 1 - x).min(y).min(ny - 1 - y) as f64 * G;
                for l in 0..2 { for c in 0..nc() { if d < ru().edge[l] + ru().hw[c] { bd.own[c + nc() * l][y * nx + x] = MULTI } } }
            } }
            b = Some(bd); continue;
        }
        let bd = b.as_mut().unwrap();
        let mask = |s: &str| lay_mask(s);
        let lay = |s: &str| -> Vec<usize> { s.chars().map(|c| (c == 'B') as usize).collect() };
        match w[0] {
            // the board's real outline, inside the rectangle; a cut-out; copper of one net only (0: none); no vias (silkscreen)
            "OUTLINE" => {
                outline = nums(&w[1..]);
                for i in 0..bd.novia.len() {
                    let d = rim_d(bd.g.pos(((i % bd.g.nx) as i32, (i / bd.g.nx) as i32)), &outline);
                    for l in 0..2 { for c in 0..nc() { if d < ru().edge[l] + ru().hw[c] { bd.own[c + nc() * l][i] = MULTI } } }
                }
            }
            "CUT" => { let q = nums(&w[1..]); for l in 0..2 { bd.stamp_static(l, 0, bbox(&q), 0.0, ru().edge[l], |p| poly_d(p, &q)); } inp.shapes.push(pour::Shape { net: 0, layers: 3, q, clr: ru().edge[0], kind: pour::Kind::Hole }) }
            "HEAD" => {
                let (id, q) = (net(w[1]), nums(&w[3..]));
                for l in lay(w[2]) { bd.stamp_static(l, id, bbox(&q), 0.0, 0.0, |p| poly_d(p, &q)); }
                inp.shapes.push(pour::Shape { net: id, layers: mask(w[2]), q, clr: 0.0, kind: pour::Kind::Bar });
            }
            "NOVIA" => { let q = nums(&w[1..]); let nv = &mut bd.novia; bd.g.each(bbox(&q), ru().vr + 0.1, |p| poly_d(p, &q), |i| nv[i] = true); }
            "NOPOUR" => inp.shapes.push(pour::Shape { net: 0, layers: mask(w[1]), q: nums(&w[2..]), clr: 0.0, kind: pour::Kind::Bar }),
            "AREA" => { inp.nets.push(net(w[1])); inp.sides.push(w.get(2).map_or(3, |s| mask(s))) }
            "STRAIGHT" => inp.straight = Some(w[1].parse().unwrap()),
            "MIRROR" => inp.mirror = Some((w[1].parse().unwrap(), w[2..].chunks(2).map(|c| (net(c[0]), net(c[1]))).collect())),
            "FLOW" => { let q = nums(&w[4..]); inp.flows.push(pour::Flow { net: net(w[1]), amps: w[2].parse().unwrap(), weight: w[3].parse().unwrap(), a: q[0], b: q[1] }) }
            "LAND" => nets.last_mut().unwrap().land = Some(w[1].parse().unwrap()),
            "CONTACT" => {
                let (id, q) = (net(w[1]), nums(&w[3..]));
                for l in lay(w[2]) { bd.stamp_static(l, id, bbox(&q), 0.0, ru().pour_clr, |p| poly_d(p, &q)); }
                inp.shapes.push(pour::Shape { net: id, layers: mask(w[2]), q, clr: ru().pour_clr, kind: pour::Kind::Contact });
            }
            "PAD" | "NPTH" | "TAP" => {
                let (id, q) = (net(w[1]), nums(&w[4..]));
                let kind = match w[0] { "TAP" => pour::Kind::Tap, _ if w[3] == "smd" => pour::Kind::Smd, _ => pour::Kind::Hole };
                inp.shapes.push(pour::Shape { net: if w[0] == "NPTH" { 0 } else { id }, layers: mask(w[2]), q: q.clone(), clr: ru().pour_clr, kind });
                let bb = bbox(&q);
                let clr = if w[0] == "NPTH" { ru().npth } else { ru().clr };
                for l in lay(w[2]) { bd.stamp_static(l, id, bb, 0.0, clr, |p| poly_d(p, &q)); }
                if w[3] == "smd" { let nv = &mut bd.novia; bd.g.each(bb, ru().via_pad, |p| poly_d(p, &q), |i| nv[i] = true); }
                else if id == bd.gnd { let ng = &mut bd.near_gnd; bd.g.each(bb, 0.8, |p| poly_d(p, &q), |i| ng[i] = true); }
            }
            "HOLE" => { let (p, d) = (nums(&w[1..3])[0], w[3].parse::<f64>().unwrap()); let nv = &mut bd.novia; bd.g.each(bbox(&[p]), d / 2.0 + ru().hole - ru().drill / 2.0, |q| seg_d(q, p, p), |i| nv[i] = true); }
            "VIA" => {
                let (id, p) = (net(w[1]), nums(&w[2..])[0]);
                for l in 0..2 { bd.stamp_static(l, id, bbox(&[p]), ru().vr, ru().clr, |q| seg_d(q, p, p)); }
                let nv = &mut bd.novia; bd.g.each(bbox(&[p]), ru().hole, |q| seg_d(q, p, p), |i| nv[i] = true);
                if id == bd.gnd { let ng = &mut bd.near_gnd; bd.g.each(bbox(&[p]), 1.0, |q| seg_d(q, p, p), |i| ng[i] = true); }
            }
            "SEG" => { let q = nums(&w[4..]); bd.stamp_static(lay(w[2])[0], net(w[1]), bbox(&q), w[3].parse::<f64>().unwrap() / 2.0, ru().clr, |p| seg_d(p, q[0], q[1])); }
            "POUR" => { let q = nums(&w[3..]); let id = net(w[1]); let l = lay(w[2])[0]; bd.stamp_static(l, id, bbox(&q), 0.0, ru().pour_clr, |p| poly_d(p, &q)); }
            "KEEP" => { let q = nums(&w[2..]); let l = lay(w[1])[0]; for c in 0..nc() { let o = &mut bd.own[c + nc() * l]; bd.g.each(bbox(&q), ru().hw[c] + 0.001, |p| poly_d(p, &q), |i| if o[i] == 0 { o[i] = MULTI }); } }
            "NET" => nets.push(Net { id: net(w[1]), w: w[2].parse().unwrap(), name: w[3].into(), terms: vec![], fan: false, land: None }),
            "T" => nets.last_mut().unwrap().terms.push(Term { comp: w[1].parse().unwrap(), layers: lay(w[2]).iter().fold(0, |m, l| m | 1 << l), p: nums(&w[3..])[0] }),
            "FAN" => nets.push(Net { id: net(w[1]), w: w[2].parse().unwrap(), name: w[5].into(), terms: vec![Term { comp: 0, layers: 1, p: nums(&w[3..5])[0] }], fan: true, land: None }),
            "#" => {}
            _ => panic!("{line}"),
        }
    }
    let mut b = b.unwrap();
    let n = b.g.nx * b.g.ny;
    if outline.is_empty() { let g = &b.g; let e = g.pos((g.nx as i32 - 1, g.ny as i32 - 1)); outline = vec![(g.x0, g.y0), (e.0, g.y0), e, (g.x0, e.1)] }
    // pours first: a track then ends anywhere in its own net's pour, and pays for crossing others where the current is
    let mut pours = (!inp.nets.is_empty()).then(|| { let mut p = pour::Pours::new(&inp, &outline, ru().edge[0]); if inp.straight.is_some() { p.start_straight(&inp); p.improve_straight(&inp, 60) } else { p.start(&inp); p.improve(&inp, 60) } p });
    if let Some(p) = &pours {
        for net in nets.iter_mut() {
            let (Some(c), from) = (net.land, net.terms[0].p) else { continue };
            let mut l = p.landings(net.id);
            l.sort_by(|a, b| { let d = |q: &(usize, P)| (q.1 .0 - from.0).hypot(q.1 .1 - from.1); d(a).partial_cmp(&d(b)).unwrap() });
            net.terms.extend(l.into_iter().take(400).map(|(l, q)| Term { comp: c, layers: 1 << l, p: q }));
        }
        let hot: Vec<f64> = p.heat.iter().copied().filter(|h| *h > 0.0).collect();
        let mean = hot.iter().sum::<f64>() / hot.len().max(1) as f64;
        b.toll = (0..2).map(|l| (0..n).map(|i| {
            let k = p.g.at(b.g.pos(((i % b.g.nx) as i32, (i / b.g.nx) as i32))) + l * p.g.n();
            if p.lab[k] == 0 { 0.0 } else if inp.nets.iter().position(|&x| x == p.lab[k]).map_or(false, |i| inp.sides[i] != 3) { 1.0 } else { // a slot in the only plane there is
                (0.1 + 2.0 * p.heat[k] / mean).min(10.0) as f32 }
        }).collect()).collect();
    }
    let mut s = Search { g: vec![0; n * 18], from: vec![0; n * 18], epoch: vec![0; n * 18], now: 0 };
    // short connections first, fan-outs before them
    let span = |n: &Net| { let q: Vec<P> = n.terms.iter().map(|t| t.p).collect(); let bb = bbox(&q); (bb.2 - bb.0) + (bb.3 - bb.1) };
    nets.sort_by(|a, c| span(a).partial_cmp(&span(c)).unwrap());
    let mut done: Vec<Vec<Conn>> = nets.iter().map(|_| vec![]).collect();
    let iters: usize = a.get(3).map_or(60, |s| s.parse().unwrap());
    // how dear a clash gets, at most, and how much dearer a contested spot gets each round
    let cap: f64 = a.get(4).map_or(200.0, |s| s.parse().unwrap());
    let step: f32 = a.get(5).map_or(0.5, |s| s.parse().unwrap());
    let mut pres = 0.5;
    let mut left = 0;
    for it in 0..iters {
        let t0 = std::time::Instant::now();
        for ni in 0..nets.len() {
            // after the first rounds only touch nets that clash
            if it > 3 && !done[ni].iter().any(|c| clash(&b, c, &nets[ni], &family(&nets, &done, ni))) { continue }
            for c in done[ni].drain(..) { b.stamp(&c.route, nets[ni].w / 2.0, nets[ni].fan, false) }
            connect(&mut b, &mut s, &nets, &mut done, ni, pres, 350);
        }
        // history on whatever still clashes
        left = 0;
        let mut marks: Vec<(usize, usize)> = vec![];
        let mut vmarks = vec![];
        for (ni, cs) in done.iter().enumerate() { for c in cs {
            if !clash(&b, c, &nets[ni], &family(&nets, &done, ni)) { continue }
            left += 1;
            if std::env::var_os("WHY").is_some() { println!("  {} {:?}", nets[ni].name, why(&b, c, &nets[ni], &family(&nets, &done, ni))) }
            cells(&b, &c.route, |l, i| if b.occ[class(nets[ni].w) + nc() * l][i] > 1 { marks.push((l, i)) });
            for v in c.route.vias.iter().chain(&c.route.gnd) { vmarks.push(b.g.cell(*v)) }
        } }
        for (l, i) in marks { b.hist[l][i] += step }
        for (x, y) in vmarks { let i = b.g.idx(x, y); if b.occ_hole[i] > 1 || b.occ[nc() - 1][i] > 1 || b.occ[nc() - 1 + nc()][i] > 1 { b.hist_via[i] += step } }
        println!("pass {it}: {left} clashing, {:.1} s", t0.elapsed().as_secs_f64());
        if left == 0 && it >= 3 { break }
        pres = (pres * 1.5f64).min(cap);
    }
    // Polish: with everything in place, lift each net and look for a cheaper way (shorter, fewer bends and vias).
    if left == 0 {
        for h in b.hist.iter_mut() { h.fill(0.0) }
        b.hist_via.fill(0.0);
        for round in 0..8 {
            let mut better = 0;
            for k in 0..nets.len() {
                let ni = if round % 2 == 0 { nets.len() - 1 - k } else { k };
                let old: Vec<Conn> = done[ni].drain(..).collect();
                for c in &old { b.stamp(&c.route, nets[ni].w / 2.0, nets[ni].fan, false) }
                let ok = connect(&mut b, &mut s, &nets, &mut done, ni, 1000.0, BEND);
                let sound = ok && !(0..nets.len()).filter(|&j| nets[j].id == nets[ni].id).any(|j| done[j].iter().any(|c| clash(&b, c, &nets[j], &family(&nets, &done, j))));
                if sound && price(&done[ni]) < price(&old) - 0.01 { better += 1; continue }
                for c in done[ni].drain(..) { b.stamp(&c.route, nets[ni].w / 2.0, nets[ni].fan, false) }
                for c in &old { b.stamp(&c.route, nets[ni].w / 2.0, nets[ni].fan, true) }
                done[ni] = old;
            }
            println!("polish {round}: {better} improved, total {:.0}", done.iter().map(|d| price(d)).sum::<f64>());
            if better == 0 { break }
        }
        left = nets.iter().enumerate().map(|(ni, n)| done[ni].iter().filter(|c| clash(&b, c, n, &family(&nets, &done, ni))).count()).sum();
    }
    let mut out = String::new();
    for cs in &done { for c in cs {
        let net = &nets[c.net];
        for s in &c.route.segs { let _ = writeln!(out, "SEG {} {} {} {:.3} {:.3} {:.3} {:.3}", net.id, if s.l == 0 { "F" } else { "B" }, net.w, s.a.0, s.a.1, s.b.0, s.b.1); }
        for v in &c.route.vias { let _ = writeln!(out, "VIA {} {:.3} {:.3}", net.id, v.0, v.1); }
        for v in &c.route.gnd { let _ = writeln!(out, "VIA {} {:.3} {:.3}", b.gnd, v.0, v.1); }
        if clash(&b, c, net, &family(&nets, &done, c.net)) { println!("CLASH {}", net.name) }
    } }
    if let Some(p) = &mut pours {
        let mut tr = vec![];
        let mut ends = vec![];
        for c in done.iter().flatten() {
            let id = nets[c.net].id;
            for s in &c.route.segs { tr.push(pour::route_shape(id, 1 << s.l, vec![s.a, s.b], nets[c.net].w / 2.0)); if nets[c.net].land.is_some() { ends.push((id, s.l, s.a)); ends.push((id, s.l, s.b)) } }
            for v in &c.route.vias { tr.push(pour::route_shape(id, 3, vec![*v], ru().vr)); if nets[c.net].land.is_some() { ends.push((id, 0, *v)); ends.push((id, 1, *v)) } }
        }
        ends.retain(|e| nets.iter().any(|n| n.land.is_some() && n.id == e.0 && n.terms[1..].iter().any(|t| b.g.cell(t.p) == b.g.cell(e.2))));
        p.tracks(&inp, &tr, &ends);
        if inp.straight.is_none() { p.improve(&inp, 120); p.finish(&inp) }
        // vias keep off everything that a track's via would, off each other, and off the clips' contacts
        let g = Grid { nx: b.g.nx, ny: b.g.ny, x0: b.g.x0, y0: b.g.y0 };
        let clips: Vec<&pour::Shape> = inp.shapes.iter().filter(|s| s.kind == pour::Kind::Contact).collect();
        let holes: Vec<&pour::Shape> = inp.shapes.iter().filter(|s| s.kind == pour::Kind::Hole).collect();
        let mut fresh: Vec<P> = vec![];
        let ok = |q: P, id: u16, clip: Option<&pour::Shape>, fresh: &mut Vec<P>| {
            let c = g.cell(q); let i = g.idx(c.0, c.1);
            let fine = !b.novia[i] && b.occ_hole[i] == 0 && (0..2).all(|l| { let k = nc() - 1 + nc() * l; (b.own[k][i] == 0 || b.own[k][i] == id) && b.occ[k][i] == 0 })
                && clips.iter().all(|s| clip.map_or(false, |c| std::ptr::eq(*s, c)) || poly_d(q, &s.q) > ru().vr + ru().via_pad)
                && holes.iter().all(|s| poly_d(q, &s.q) > ru().vr + ru().pour_clr + 0.2) // out of the thermal reliefs
                && fresh.iter().all(|v| (v.0 - q.0).hypot(v.1 - q.1) >= ru().hole);
            if fine { fresh.push(q) }
            fine
        };
        let poured = |net: u16, l: usize| inp.nets.iter().position(|&x| x == net).map_or(false, |i| inp.sides[i] & (1 << l) != 0);
        let whole = |net: u16| poured(net, 0) && poured(net, 1);
        // a clip's contact on a net without a pour (on both sides) has two vias of its own, as far from the board's edge as they go
        for s in &clips {
            if whole(s.net) || s.layers != 3 { continue }
            let bb = bbox(&s.q);
            let mut c: Vec<P> = vec![];
            let (nx, ny) = (((bb.2 - bb.0) / 0.5) as i32, ((bb.3 - bb.1) / 0.5) as i32);
            for y in 0..=ny { for x in 0..=nx { let q = (bb.0 + x as f64 * 0.5, bb.1 + y as f64 * 0.5); if rim_d(q, &s.q) > 1.0 { c.push(q) } } }
            c.sort_by(|a, b| rim_d(*b, &outline).partial_cmp(&rim_d(*a, &outline)).unwrap());
            let mut got: Vec<P> = vec![];
            for q in c { if got.len() < 2 && got.iter().all(|w| (w.0 - q.0).hypot(w.1 - q.1) > 5.0) && ok(q, s.net, Some(s), &mut fresh) { let _ = writeln!(out, "VIA {} {:.3} {:.3}", s.net, q.0, q.1); got.push(q) } }
        }
        let st = p.stitch(&inp, |q, id| ok(q, id, None, &mut fresh));
        println!("stitching vias: {}", st.len());
        for (id, v) in st { let _ = writeln!(out, "VIA {} {:.3} {:.3}", id, v.0, v.1); }
        let pts = |q: &[P]| q.iter().map(|p| format!("{:.3} {:.3}", p.0, p.1)).collect::<Vec<_>>().join(" ");
        for o in p.outlines(&inp) {
            let _ = writeln!(out, "AREA {} {} {} {}", o.net, ["F", "B"][o.l], o.rank, pts(&o.outer));
            for h in &o.holes { let _ = writeln!(out, "VOID {}", pts(h)); }
        }
        for s in &clips {
            if whole(s.net) { continue }
            for l in 0..2 { if poured(s.net, l) { continue } if s.layers & (1 << l) != 0 { let _ = writeln!(out, "AREA {} {} {} {}", s.net, ["F", "B"][l], inp.nets.len(), pts(&s.q)); } }
        }
    }
    std::fs::write(&a[2], out).unwrap();
    // a net is done when its connections join all its components, and a poured one when its copper joins all its pads
    let mut open = 0;
    for x in pours.iter().flat_map(|p| p.split(&inp.nets)) {
        let id = format!("# {x} ");
        println!("OPEN pour {}", txt.lines().find_map(|l| l.strip_prefix(&id)).unwrap_or(&x.to_string())); open += 1
    }
    for (ni, n) in nets.iter().enumerate() {
        let mut c: Vec<usize> = n.terms.iter().map(|t| t.comp).collect();
        c.sort(); c.dedup();
        if done[ni].len() < if n.fan { 1 } else { c.len() - 1 } { println!("OPEN {}", n.name); open += 1 }
    }
    std::process::exit((left + open > 0) as i32);
}
fn cells(b: &Board, r: &Route, mut f: impl FnMut(usize, usize)) {
    for s in &r.segs {
        let (a, e) = (b.g.cell(s.a), b.g.cell(s.b));
        let k = (e.0 - a.0).abs().max((e.1 - a.1).abs());
        for t in 0..=k { f(s.l, b.g.idx(a.0 + (e.0 - a.0).signum() * t, a.1 + (e.1 - a.1).signum() * t)) }
    }
}
/// Every connection of the same electrical net that comes near this one's pads (a net can have several entries: links, fan-outs).
fn family<'a>(nets: &[Net], done: &'a [Vec<Conn>], ni: usize) -> Vec<&'a Conn> {
    let near = |c: &Conn| c.route.segs.iter().any(|s| nets[ni].terms.iter().any(|t| seg_d(t.p, s.a, s.b) < 2.0));
    (0..nets.len()).filter(|&j| nets[j].id == nets[ni].id).flat_map(|j| done[j].iter()).filter(|c| near(c)).collect()
}
/// How many of a route's objects lie too close to an object of half-width hw centred at p.
fn covers(r: &Route, l: usize, p: P, hw: f64) -> u16 {
    r.segs.iter().filter(|s| s.l == l && seg_d(p, s.a, s.b) < r.w / 2.0 + ru().clr + hw - 1e-6).count() as u16
        + r.vias.iter().chain(&r.gnd).filter(|v| (p.0 - v.0).hypot(p.1 - v.1) < ru().vr + ru().clr + hw - 1e-6).count() as u16
}
/// Does this (stamped) route come too close to another one?
fn clash(b: &Board, c: &Conn, net: &Net, kin: &[&Conn]) -> bool { why(b, c, net, kin).is_some() }
fn why(b: &Board, c: &Conn, net: &Net, kin: &[&Conn]) -> Option<(char, P)> {
    let (r, k) = (&c.route, class(net.w));
    let mut bad = None;
    cells(b, r, |l, i| {
        if bad.is_some() || b.occ[k + nc() * l][i] == 0 { return }
        let p = b.g.pos(((i % b.g.nx) as i32, (i / b.g.nx) as i32));
        let home = net.terms.iter().any(|e| (p.0 - e.p.0).hypot(p.1 - e.p.1) < HOME);
        let mine: u16 = if home { kin.iter().map(|q| covers(&q.route, l, p, ru().hw[k])).sum() } else { covers(r, l, p, ru().hw[k]) };
        if b.occ[k + nc() * l][i] > mine { bad = Some((['F', 'B'][l], p)) }
    });
    for v in r.vias.iter().chain(&r.gnd) {
        let c = b.g.cell(*v); let i = b.g.idx(c.0, c.1);
        for l in 0..2 { if b.occ[nc() - 1 + nc() * l][i] > covers(r, l, *v, ru().vr) { bad = Some(('v', *v)) } }
        let holes = r.vias.iter().chain(&r.gnd).filter(|w| (w.0 - v.0).hypot(w.1 - v.1) < ru().hole - 1e-6).count() as u16;
        if b.occ_hole[i] > holes { bad = Some(('h', *v)) }
    }
    bad
}

/// "F", "B" or "FB" as bits 1 and 2.
fn lay_mask(s: &str) -> u8 { s.chars().fold(0, |m, c| m | if c == 'B' { 2 } else { 1 }) }
