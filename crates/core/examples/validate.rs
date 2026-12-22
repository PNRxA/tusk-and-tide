//! Checks every content file. Exit code 1 when anything is broken.
use tt_core::{content::Content, validate::validate};
fn main() {
    let (c, mut errors) = Content::parse();
    let report = validate(&c);
    errors.extend(report.errors);
    println!(
        "{} cards, {} statuses, {} relics, {} potions, {} enemies, {} encounters, {} events",
        c.cards.len(), c.statuses.len(), c.relics.len(), c.potions.len(), c.enemies.len(), c.encounters.len(), c.events.len()
    );
    for w in &report.warnings { println!("warning: {w}"); }
    for e in &errors { println!("ERROR: {e}"); }
    println!("{} errors, {} warnings", errors.len(), report.warnings.len());
    if !errors.is_empty() { std::process::exit(1); }
}
