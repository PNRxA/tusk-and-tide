//! Prints generated rules text for everything: `cargo run -p tt-core --example cards [filter]`.
use tt_core::compendium::compendium;
fn main() {
    let want = std::env::args().nth(1).unwrap_or_default();
    let strip = |s: &str| { let mut out = String::new(); let mut on = true; for c in s.chars() { match c { '[' => on = false, ']' => on = true, c if on => out.push(c), _ => {} } } out };
    let c = compendium();
    for e in &c.cards {
        for v in std::iter::once(&e.base).chain(&e.upgraded) {
            let line = strip(&v.text);
            if format!("{:?} {} {line}", v.pool, v.id).to_lowercase().contains(&want.to_lowercase()) { println!("{:3} {:?} {} [{}] {line}", line.len(), v.pool, v.name, v.cost); }
        }
    }
    for e in &c.enemies { for m in &e.moves { let line = format!("{}: {}: {}", e.name, m.name, strip(&m.text)); if line.to_lowercase().contains(&want.to_lowercase()) { println!("    {line}"); } } }
}
