//! Copper as a resistive sheet: where current goes in a pour, and what it loses on the way.
//! Two layers of square cells. A cell conducts to its neighbours of the same net, and to the cell on the other layer
//! where something (a plated hole, or stitching vias) joins them.
use crate::P;

pub const OZ1: f64 = 1.724e-8 / 35e-6; // ohms per square of 1 oz copper at 20 C
const PLATING: f64 = 20e-6; // of a via's barrel, m
const BOARD: f64 = 1.6e-3; // barrel length, m
/// Conductance of a via's barrel, siemens. `d` is the drill in mm.
pub fn barrel(d: f64) -> f64 { std::f64::consts::PI * d * 1e-3 * PLATING / (1.724e-8 * BOARD) }

pub struct Grid { pub nx: usize, pub ny: usize, pub x0: f64, pub y0: f64, pub h: f64 }
impl Grid {
    pub fn n(&self) -> usize { self.nx * self.ny }
    pub fn pos(&self, i: usize) -> P { (self.x0 + (i % self.nx) as f64 * self.h, self.y0 + (i / self.nx) as f64 * self.h) }
    pub fn at(&self, p: P) -> usize {
        let f = |v: f64, n: usize| (v / self.h).round().clamp(0.0, n as f64 - 1.0) as usize;
        f(p.1 - self.y0, self.ny) * self.nx + f(p.0 - self.x0, self.nx)
    }
    /// The up to 4 cells beside this one.
    pub fn beside(&self, i: usize) -> impl Iterator<Item = usize> {
        let (x, y, nx, ny) = (i % self.nx, i / self.nx, self.nx, self.ny);
        [(x > 0, i.wrapping_sub(1)), (x + 1 < nx, i + 1), (y > 0, i.wrapping_sub(nx)), (y + 1 < ny, i + nx)].into_iter().filter(|c| c.0).map(|c| c.1)
    }
}

/// One net's copper as a resistor network. Node i + n * layer.
pub struct Mesh { ids: Vec<u32>, back: Vec<usize>, edges: Vec<(u32, u32, f64)>, diag: Vec<f64> }
impl Mesh {
    /// `mine(l, i)`: is this cell the net's copper? `solid(l, i)`: is it part of a pad (as good as an equipotential)?
    /// `join(i)`: conductance between the layers here.
    pub fn new(g: &Grid, mine: impl Fn(usize, usize) -> bool, solid: impl Fn(usize, usize) -> bool, join: impl Fn(usize) -> f64) -> Mesh {
        let n = g.n();
        let (mut ids, mut back) = (vec![u32::MAX; 2 * n], vec![]);
        for k in 0..2 * n { if mine(k / n, k % n) { ids[k] = back.len() as u32; back.push(k) } }
        let mut m = Mesh { edges: vec![], diag: vec![0.0; back.len()], ids, back };
        for a in 0..m.back.len() {
            let (l, i) = (m.back[a] / n, m.back[a] % n);
            for j in g.beside(i).filter(|&j| j > i) {
                let b = m.ids[j + l * n];
                if b != u32::MAX { m.edge(a, b as usize, if solid(l, i) && solid(l, j) { 100.0 / OZ1 } else { 1.0 / OZ1 }) }
            }
            if l == 0 { let (b, c) = (m.ids[i + n], join(i)); if b != u32::MAX && c > 0.0 { m.edge(a, b as usize, c) } }
        }
        m
    }
    fn edge(&mut self, a: usize, b: usize, c: f64) { self.edges.push((a as u32, b as u32, c)); self.diag[a] += c; self.diag[b] += c }
    /// Volts at every node with the given amps going in (positive) and out. `v` is the first guess and the answer.
    /// Conjugate gradients. The error left, relative to the current put in, is returned: near 1 when the copper is in two pieces.
    pub fn solve(&self, amps: &[(usize, f64)], v: &mut Vec<f64>, good: f64) -> f64 {
        let n = self.back.len();
        v.resize(n, 0.0);
        let mut r = vec![0.0; n];
        for &(k, a) in amps { let i = self.ids[k]; if i == u32::MAX { return 1.0 } r[i as usize] += a }
        let size = r.iter().map(|a| a * a).sum::<f64>().sqrt();
        let mul = |x: &[f64], y: &mut [f64]| {
            y.fill(0.0);
            for &(a, b, c) in &self.edges { let d = c * (x[a as usize] - x[b as usize]); y[a as usize] += d; y[b as usize] -= d }
        };
        let mut q = vec![0.0; n];
        mul(v, &mut q);
        for i in 0..n { r[i] -= q[i] }
        let z = |r: &[f64]| -> Vec<f64> { r.iter().zip(&self.diag).map(|(r, d)| if *d > 0.0 { r / d } else { 0.0 }).collect() };
        let mut zz = z(&r);
        let mut p = zz.clone();
        let mut rz: f64 = r.iter().zip(&zz).map(|(a, b)| a * b).sum();
        let mut err = 1.0;
        for _ in 0..6000 {
            err = r.iter().map(|a| a * a).sum::<f64>().sqrt() / size;
            if err < good { break }
            mul(&p, &mut q);
            let al = rz / p.iter().zip(&q).map(|(a, b)| a * b).sum::<f64>();
            if !al.is_finite() { break }
            for i in 0..n { v[i] += al * p[i]; r[i] -= al * q[i] }
            zz = z(&r);
            let new: f64 = r.iter().zip(&zz).map(|(a, b)| a * b).sum();
            for i in 0..n { p[i] = zz[i] + new / rz * p[i] }
            rz = new;
        }
        err
    }
    /// Watts lost in each cell, over the whole grid (both layers), added to `w`.
    pub fn loss(&self, v: &[f64], w: &mut [f64]) -> f64 {
        let mut t = 0.0;
        for &(a, b, c) in &self.edges {
            let (a, b) = (a as usize, b as usize);
            let e = c * (v[a] - v[b]).powi(2);
            t += e; w[self.back[a]] += e / 2.0; w[self.back[b]] += e / 2.0;
        }
        t
    }
    /// Amps from the front to the back in each cell where the layers are joined.
    pub fn across(&self, v: &[f64], n: usize, out: &mut [f64]) {
        for &(a, b, c) in &self.edges { let (i, j) = (self.back[a as usize], self.back[b as usize]); if j == i + n { out[i] += (c * (v[a as usize] - v[b as usize])).abs() } }
    }
    /// Volts from an earlier solution of much the same copper, given over the whole grid; and back.
    pub fn load(&self, old: &[f64]) -> Vec<f64> { self.back.iter().map(|&k| old[k]).collect() }
    pub fn store(&self, v: &[f64], old: &mut [f64]) { for (i, &k) in self.back.iter().enumerate() { old[k] = v[i] } }
    pub fn volt(&self, v: &[f64], k: usize) -> Option<f64> { let i = self.ids[k]; (i != u32::MAX).then(|| v[i as usize]) }
}

/// `router measure fill.txt`: resistances of a finished board's copper, from what KiCad filled (written by kicad/measure.py).
/// False if a path is open, or over the limit that board.json gives it.
pub fn measure(path: &str) -> bool {
    let txt = std::fs::read_to_string(path).expect("fill file");
    let mut g = Grid { nx: 0, ny: 0, x0: 0.0, y0: 0.0, h: 1.0 };
    let mut cu: Vec<Vec<char>> = vec![vec![], vec![]];
    let (mut vias, mut probes) = (vec![], vec![]);
    for l in txt.lines() {
        let w: Vec<&str> = l.split_whitespace().collect();
        let f = |k: usize| w[k].parse::<f64>().unwrap();
        match w[0] {
            "GRID" => g = Grid { nx: f(1) as usize, ny: f(2) as usize, x0: f(3), y0: f(4), h: f(5) },
            "F" => cu[0].extend(w[1].chars()), "B" => cu[1].extend(w[1].chars()),
            "VIA" => vias.push((w[1].chars().next().unwrap(), (f(2), f(3)), f(4))),      // net letter, place, drill
            "R" => probes.push((w[1].chars().next().unwrap(), w[2].to_string(), w[3].to_string(), w[4].to_string(), w[5].to_string(), w[6].parse::<f64>().ok())), // net letter, name, cells in, cells out, cells of the tap, most milliohms
            _ => panic!("{l}"),
        }
    }
    let n = g.n();
    let list = |s: &str| -> Vec<usize> { s.split(',').map(|c| c.parse().unwrap()).collect() };
    let mut good = true;
    for (net, name, from, to, tap, most) in probes {
        let mut join = vec![0.0; n];
        for (v, p, d) in &vias { if *v == net { join[g.at(*p)] += barrel(*d) } }
        let m = Mesh::new(&g, |l, i| cu[l][i] == net, |_, _| false, |i| join[i]);
        let (a, b) = (list(&from), list(&to));
        let amps: Vec<(usize, f64)> = a.iter().map(|&k| (k, 1.0 / a.len() as f64)).chain(b.iter().map(|&k| (k, -1.0 / b.len() as f64))).collect();
        let mut v = vec![];
        let err = m.solve(&amps, &mut v, 1e-6);
        if err > 1e-3 { println!("{name:28} not connected"); good = false; continue }
        let mut w = vec![0.0; 2 * n];
        let r = m.loss(&v, &mut w); // at 1 A, watts are ohms
        print!("{name:28} {:7.3} mOhm", r * 1e3);
        if let Some(m) = most { let over = r * 1e3 > m + 5e-4; print!("   limit {m:.3}{}", if over { " OVER" } else { "" }); good &= !over }
        if tap != "-" { // how far the tap sits from the pad's average: what the copper adds to a Kelvin reading
            let mean = b.iter().filter_map(|&k| m.volt(&v, k)).sum::<f64>() / b.len() as f64;
            let t = list(&tap); let at: Vec<f64> = t.iter().filter_map(|&k| m.volt(&v, k)).collect();
            print!("   at the tap {:+.4} mOhm", (at.iter().sum::<f64>() / at.len() as f64 - mean) * 1e3);
        }
        println!();
    }
    good
}

#[cfg(test)]
mod tests {
    use super::*;
    fn strip(layers: usize, join: f64) -> f64 { // 40 squares end to end: 41 x 1 cells
        let g = Grid { nx: 41, ny: 1, x0: 0.0, y0: 0.0, h: 1.0 };
        let m = Mesh::new(&g, |l, _| l < layers, |_, _| false, |i| if i == 0 || i == 40 { join } else { 0.0 });
        let mut v = vec![];
        assert!(m.solve(&[(0, 1.0), (40, -1.0)], &mut v, 1e-9) < 1e-8);
        m.loss(&v, &mut vec![0.0; 82])
    }
    #[test]
    fn a_strip_is_its_squares() { assert!((strip(1, 0.0) / (40.0 * OZ1) - 1.0).abs() < 1e-6) }
    #[test]
    fn two_joined_layers_halve_it() { assert!((strip(2, 1e6) / (20.0 * OZ1) - 1.0).abs() < 1e-3) }
    #[test]
    fn two_pieces_do_not_solve() {
        let g = Grid { nx: 9, ny: 1, x0: 0.0, y0: 0.0, h: 1.0 };
        let m = Mesh::new(&g, |l, i| l == 0 && i != 4, |_, _| false, |_| 0.0);
        assert!(m.solve(&[(0, 1.0), (8, -1.0)], &mut vec![], 1e-6) > 1e-3);
    }
}
