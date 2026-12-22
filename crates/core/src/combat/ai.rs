//! Enemy move selection.
use super::*;

impl Fight<'_> {
    /// Decide what a unit does next turn. A pending phase transition is kept.
    pub(super) fn choose_move(&mut self, id: UnitId) {
        let Some(u) = self.c.unit(id) else { return };
        // Stunned units keep the move they never got to make.
        if u.next.is_some() { return; }
        let Some(def) = self.db.enemies.get(&u.sprite) else { return };
        let mut u = u.clone();
        let mut ai = &def.ai;
        let mut path = String::new();
        if let Ai::Phases { start, phases } = ai {
            path = format!("p{}", u.phase);
            ai = match u.phase.checked_sub(1).and_then(|i| phases.get(i)) { Some(p) => &p.ai, None => start };
        }
        let mv = self.choose(ai, &mut u, path);
        if let Some(x) = self.unit(id) { x.cursors = u.cursors; x.next = mv; }
    }

    fn choose(&mut self, ai: &'static Ai, u: &mut Unit, path: String) -> Option<Id> {
        match ai {
            Ai::Cycle(l) => {
                let i = u.cursors.entry(path).or_default();
                let m = l.get(*i % l.len().max(1)).cloned();
                *i = (*i + 1) % l.len().max(1);
                m
            }
            Ai::Open(first, then) => {
                let i = u.cursors.entry(path.clone()).or_default();
                if let Some(m) = first.get(*i) { *i += 1; return Some(m.clone()); }
                self.choose(then, u, path + "o")
            }
            Ai::Weighted(l) => {
                let run = |m: &Id| u.last.iter().rev().take_while(|x| *x == m).count() as i32;
                let w: Vec<i32> = l.iter().map(|(m, w, max)| if *max > 0 && run(m) >= *max { 0 } else { *w }).collect();
                let i = weighted(&mut self.c.rng, &w).unwrap_or(0);
                l.get(i).map(|x| x.0.clone())
            }
            Ai::Switch(l, other) => {
                let ctx = Ctx { me: u.id, kind: CtxKind::Move, stacks: 1, ..Ctx::default() };
                for (i, (c, a)) in l.iter().enumerate() { if self.cond(c, &ctx) { return self.choose(a, u, format!("{path}s{i}")); } }
                self.choose(other, u, path + "e")
            }
            Ai::Phases { start, .. } => self.choose(start, u, path + "n"),
        }
    }

    /// Enter the next boss phase when HP has fallen far enough.
    pub(super) fn check_phase(&mut self, id: UnitId) {
        let Some(u) = self.c.unit(id).filter(|u| u.alive && !u.forced) else { return };
        let Some(Ai::Phases { phases, .. }) = self.db.enemies.get(&u.sprite).map(|d| &d.ai) else { return };
        let Some(p) = phases.get(u.phase) else { return };
        if i64::from(u.hp) * 100 >= i64::from(u.max_hp) * i64::from(p.below_pct) { return; }
        if let Some(u) = self.unit(id) { u.phase += 1; u.next = Some(p.transition.clone()); u.forced = true; }
        self.ev.push(GameEvent::Popup { unit: id, text: "!".into() });
    }

    pub(super) fn act(&mut self, id: UnitId) {
        let look = self.look();
        let Some(u) = look.unit(id).filter(|u| u.alive) else { return };
        if !look.can_act(id) { self.ev.push(GameEvent::Popup { unit: id, text: "Stunned".into() }); return; }
        let Some(m) = look.next_move(u) else { return };
        let changing = match self.db.enemies.get(&u.sprite).map(|d| &d.ai) {
            Some(Ai::Phases { phases, .. }) if u.forced => u.phase.checked_sub(1).and_then(|i| phases.get(i)),
            _ => None,
        };
        if let Some(p) = changing && let Some(u) = self.unit(id) {
            if p.sprite.is_some() { u.form.clone_from(&p.sprite); }
            let sprite = u.form.clone().unwrap_or_else(|| u.sprite.clone());
            self.ev.push(GameEvent::PhaseChanged { unit: id, sprite, name: m.name.clone() });
        }
        if let Some(u) = self.unit(id) {
            u.next = None;
            u.forced = false;
            u.last.push(m.id.clone());
            if u.last.len() > 6 { u.last.remove(0); }
        }
        self.check_phase(id);
        self.ev.push(GameEvent::EnemyMove { unit: id, name: m.name.clone(), intent: m.intent });
        self.fired.push(Op::Frame(exec::Frame::new(Ctx { me: id, kind: CtxKind::Move, stacks: 1, ..Ctx::default() }, &m.effects)));
    }
}
