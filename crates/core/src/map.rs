//! Act maps: six paths climbing a 7 x 15 grid to a boss.
use crate::{model::*, protocol::*};
use rand::Rng;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

pub const ROWS: i32 = 15;
pub const COLS: i32 = 7;
const PATHS: usize = 6;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Map { pub nodes: Vec<MapNode>, pub at: Option<u32>, pub visited: Vec<u32> }

impl Map {
    pub fn node(&self, id: u32) -> Option<&MapNode> { self.nodes.iter().find(|n| n.id == id) }
    /// Where the party can go next.
    pub fn options(&self) -> Vec<u32> {
        match self.at { Some(at) => self.node(at).map(|n| n.next.clone()).unwrap_or_default(), None => self.nodes.iter().filter(|n| n.row == 0).map(|n| n.id).collect() }
    }

    pub fn generate(rng: &mut Rand, act: i32, more_elites: bool) -> Map { if act >= 4 { Map::finale() } else { Map::climb(rng, more_elites) } }

    /// Act 4: a short, straight road.
    fn finale() -> Map {
        let kinds = [NodeKind::Rest, NodeKind::Shop, NodeKind::Elite, NodeKind::Boss];
        let last = kinds.len() as u32 - 1;
        let nodes = kinds.into_iter().enumerate().map(|(i, kind)| MapNode { id: i as u32, row: i as i32, col: COLS / 2, kind, next: if i as u32 == last { vec![] } else { vec![i as u32 + 1] } }).collect();
        Map { nodes, at: None, visited: vec![] }
    }

    fn climb(rng: &mut Rand, more_elites: bool) -> Map {
        // edges[(row, col)] = columns in the next row
        let mut edges: BTreeMap<(i32, i32), BTreeSet<i32>> = BTreeMap::new();
        let mut first = -1;
        for path in 0..PATHS {
            let mut col = rng.random_range(0..COLS);
            // The first two paths never share a start, so there is always a choice.
            while path == 1 && col == first { col = rng.random_range(0..COLS); }
            if path == 0 { first = col; }
            for row in 0..ROWS - 1 {
                let mut to = (col + rng.random_range(-1..=1)).clamp(0, COLS - 1);
                // No crossing: a neighbour's edge must not go past ours.
                if to > col && edges.get(&(row, col + 1)).is_some_and(|e| e.contains(&col)) { to = col; }
                if to < col && edges.get(&(row, col - 1)).is_some_and(|e| e.contains(&col)) { to = col; }
                edges.entry((row, col)).or_default().insert(to);
                col = to;
            }
            edges.entry((ROWS - 1, col)).or_default();
        }
        let boss = (ROWS * COLS) as u32;
        let id = |row: i32, col: i32| (row * COLS + col) as u32;
        let mut nodes: Vec<MapNode> = edges.iter().map(|(&(row, col), next)| MapNode {
            id: id(row, col), row, col, kind: NodeKind::Combat, next: if row == ROWS - 1 { vec![boss] } else { next.iter().map(|c| id(row + 1, *c)).collect() },
        }).collect();
        for i in 0..nodes.len() {
            let n = &nodes[i];
            let parents: Vec<&MapNode> = nodes.iter().filter(|p| p.next.contains(&n.id)).collect();
            let siblings: Vec<NodeKind> = parents.iter().flat_map(|p| p.next.iter()).filter(|s| **s < n.id).filter_map(|s| nodes.iter().find(|x| x.id == *s)).map(|x| x.kind).collect();
            let kind = match n.row {
                0 => NodeKind::Combat,
                8 => NodeKind::Treasure,
                r if r == ROWS - 1 => NodeKind::Rest,
                row => {
                    let table = [(NodeKind::Combat, 45), (NodeKind::Event, 24), (NodeKind::Elite, if more_elites { 15 } else { 9 }), (NodeKind::Rest, 12), (NodeKind::Shop, 7)];
                    let allowed = |k: NodeKind, strict: bool| match k {
                        NodeKind::Elite | NodeKind::Rest if row < 5 => false,
                        NodeKind::Rest if row == ROWS - 2 => false,
                        NodeKind::Elite | NodeKind::Rest | NodeKind::Shop => !parents.iter().any(|p| p.kind == k) && !(strict && siblings.contains(&k)),
                        k => !(strict && k == NodeKind::Event && siblings.contains(&k)),
                    };
                    let weights: Vec<i32> = table.iter().map(|(k, w)| if allowed(*k, true) { *w } else { 0 }).collect();
                    weighted(rng, &weights).map_or(NodeKind::Combat, |i| table[i].0)
                }
            };
            nodes[i].kind = kind;
        }
        nodes.push(MapNode { id: boss, row: ROWS, col: COLS / 2, kind: NodeKind::Boss, next: vec![] });
        Map { nodes, at: None, visited: vec![] }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn maps_follow_the_rules() {
        for seed in 0..300 {
            let m = Map::generate(&mut stream(&seed.to_string(), "map"), 1, seed % 2 == 0);
            let get = |id: u32| m.node(id).unwrap();
            assert!(m.options().len() >= 2);
            for n in &m.nodes {
                assert_eq!(n.next.is_empty(), n.kind == NodeKind::Boss);
                match n.row { 0 => assert_eq!(n.kind, NodeKind::Combat), 8 => assert_eq!(n.kind, NodeKind::Treasure), 14 => assert_eq!(n.kind, NodeKind::Rest), _ => {} }
                if n.row < 5 { assert!(!matches!(n.kind, NodeKind::Elite | NodeKind::Rest)); }
                for t in &n.next {
                    let t = get(*t);
                    assert_eq!(t.row, n.row + 1);
                    if matches!(n.kind, NodeKind::Elite | NodeKind::Rest | NodeKind::Shop) && n.row != 7 { assert_ne!(n.kind, t.kind); }
                    // no crossing edges
                    for o in m.nodes.iter().filter(|o| o.row == n.row && o.col > n.col && t.kind != NodeKind::Boss) {
                        for u in &o.next { assert!(get(*u).col >= t.col, "crossing at {} / {}", n.id, o.id); }
                    }
                }
            }
        }
        assert_eq!(Map::generate(&mut stream("x", "map"), 4, false).nodes.len(), 4);
    }
}
