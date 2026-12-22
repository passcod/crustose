//! Small boards with known answers, through the program itself.
use std::process::Command;
fn run(name: &str, problem: &str) -> (bool, String) {
    let d = std::path::PathBuf::from(env!("CARGO_TARGET_TMPDIR"));
    let (i, o) = (d.join(format!("{name}.in")), d.join(format!("{name}.out")));
    std::fs::write(&i, problem).unwrap();
    std::fs::write(&o, "").unwrap();
    let r = Command::new(env!("CARGO_BIN_EXE_router")).args([&i, &o]).output().unwrap();
    (r.status.success(), std::fs::read_to_string(&o).unwrap())
}
fn pad(net: u16, layers: &str, kind: &str, x: f64, y: f64, r: f64) -> String {
    format!("PAD {net} {layers} {kind} {} {} {} {} {} {} {} {}\n", x - r, y - r, x + r, y - r, x + r, y + r, x - r, y + r)
}
const RULES: &str = "RULE pair 0\nRULE edge_f 0.3\nRULE edge_b 0.3\nRULE clearance 0.2\n";
fn numbers<'a>(out: &'a str, kind: &'a str) -> impl Iterator<Item = Vec<f64>> + 'a {
    out.lines().filter(move |l| l.starts_with(kind)).map(|l| l.split_whitespace().filter_map(|w| w.parse().ok()).collect())
}

#[test]
fn a_track_goes_round_a_cut_out() {
    let p = format!("{RULES}BOARD 0 0 20 20 0\nCUT 9 4 11 4 11 16 9 16\n{}{}NET 1 0.4 A\nT 0 F 4 10\nT 1 F 16 10\n", pad(1, "F", "smd", 4.0, 10.0, 0.5), pad(1, "F", "smd", 16.0, 10.0, 0.5));
    let (ok, out) = run("cut", &p);
    assert!(ok);
    let mut over = 0;
    for s in numbers(&out, "SEG") { // net, width, ends
        for k in 0..=100 {
            let t = k as f64 / 100.0;
            let (x, y) = (s[2] + t * (s[4] - s[2]), s[3] + t * (s[5] - s[3]));
            let d = (9.0 - x).max(x - 11.0).max(0.0).hypot((4.0 - y).max(y - 16.0).max(0.0));
            // half a millimetre, less what a diagonal 0.1 mm step can cut off a round corner (export.py adds a margin for it)
            assert!(d >= 0.495, "{d} mm from the cut-out at {x} {y}");
            if x > 9.0 && x < 11.0 { over += 1 }
        }
    }
    assert!(over > 0);
}
#[test]
fn a_net_without_a_way_is_a_failure() {
    let p = format!("{RULES}BOARD 0 0 20 20 0\nCUT 9 -1 11 -1 11 21 9 21\n{}{}NET 1 0.4 A\nT 0 F 4 10\nT 1 F 16 10\n", pad(1, "F", "smd", 4.0, 10.0, 0.5), pad(1, "F", "smd", 16.0, 10.0, 0.5));
    assert!(!run("wall", &p).0);
}
#[test]
fn a_pour_that_cannot_join_its_pads_is_a_failure() {
    for style in ["", "STRAIGHT 0.01\n"] {
        let board = |cut: &str| format!("{RULES}BOARD 0 0 20 20 0\n{cut}{style}AREA 1\nAREA 2\n{}{}{}", pad(1, "F", "smd", 4.0, 14.0, 1.0), pad(1, "F", "smd", 16.0, 14.0, 1.0), pad(2, "F", "smd", 4.0, 4.0, 1.0));
        assert!(run("joined", &board("")).0, "{style}");
        assert!(!run("split", &board("CUT 9 -1 11 -1 11 21 9 21\n")).0, "{style}");
    }
}
/// Two nets side by side, one with ten times the current.
fn halves() -> String {
    let mut p = format!("{RULES}RULE pour 0.4\nBOARD 0 0 40 20 0\nAREA 1\nAREA 2\n");
    for (n, y) in [(1, 6.0), (2, 14.0)] { for x in [4.0, 36.0] { p += &pad(n, "FB", "th", x, y, 1.0) } }
    p + "FLOW 1 10 1 4 6 36 6\nFLOW 2 1 1 4 14 36 14\n"
}
#[test]
fn copper_goes_where_the_current_is() {
    let (ok, out) = run("halves", &halves());
    assert!(ok);
    let area = |net: f64| -> f64 {
        numbers(&out, "AREA").filter(|a| a[0] == net).map(|a| { let q: Vec<_> = a[2..].chunks(2).collect(); (0..q.len()).map(|i| { let (a, b) = (q[i], q[(i + 1) % q.len()]); a[0] * b[1] - b[0] * a[1] }).sum::<f64>() / 2.0 }).sum()
    };
    assert!(area(1.0) > 1.3 * area(2.0), "{} {}", area(1.0), area(2.0));
}
#[test]
fn same_input_same_output() { assert_eq!(run("once", &halves()).1, run("twice", &halves()).1) }
#[test]
fn straight_zones_have_square_corners_and_mirror() {
    let p = halves().replace("AREA 1\n", "STRAIGHT 0.01\nMIRROR 20\nAREA 1\n");
    let (ok, out) = run("straight", &p);
    assert!(ok);
    let mut seen = 0;
    for a in numbers(&out, "AREA") {
        let q: Vec<(f64, f64)> = a[2..].chunks(2).map(|c| (c[0], c[1])).collect();
        for i in 0..q.len() { let (a, b) = (q[i], q[(i + 1) % q.len()]); assert!(a.0 == b.0 || a.1 == b.1, "slanted: {a:?} {b:?}") }
        assert!(q.iter().all(|a| q.iter().any(|b| (a.0 + b.0 - 40.0).abs() < 1e-6 && a.1 == b.1)), "not mirrored: {q:?}");
        seen += 1;
    }
    assert_eq!(seen, 4);
}
