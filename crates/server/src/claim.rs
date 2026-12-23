//! Coming back to a seat in a party that has moved.
//!
//! A game at home has another online code every time, so a friend who comes back on another day cannot tell from the code whose
//! game it is. The party has a lasting name instead, which the host's server says to everybody at the door. That name proves
//! nothing: anybody who has heard it can say it. So the friend must not simply send the token of their seat there. Both sides
//! show that they know the seat, and nobody learns anything they could use:
//!
//! - The key is the hash of the seat's token. The host's save has it, the friend can compute it, and nobody else has either. It belongs
//!   to one seat, so not even others of the same party can stand in for the host or for each other.
//! - Each side adds a random number of its own, so that a proof is good for one connection only.
//! - The online code is part of it: the friend's side takes the code that was typed, the host's side the one it is really online with. A
//!   stranger with a code of their own who passes everything on between the two has proofs that fit neither.
use crate::util;
use ring::hmac;

/// What both sides have to agree on.
#[derive(Clone, Debug)]
pub struct Claim<'a> {
    pub code: &'a str,
    pub party: &'a str,
    pub friends_nonce: &'a str,
    pub hosts_nonce: &'a str,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Side {
    Friend,
    Host,
}

impl Claim<'_> {
    fn text(&self, side: Side) -> Option<String> {
        // Each of them has one shape, so no two claims have the same text.
        let sound = !self.code.is_empty() && !self.code.contains('\n') && [self.party, self.friends_nonce, self.hosts_nonce].into_iter().all(util::is_id);
        sound.then(|| format!("tusk-and-tide seat 1\n{side:?}\n{}\n{}\n{}\n{}", self.code, self.party, self.friends_nonce, self.hosts_nonce))
    }
    /// `None`: the other side has sent nonsense.
    pub fn proof(&self, side: Side, token_hash: &str) -> Option<String> {
        let key = hmac::Key::new(hmac::HMAC_SHA256, token_hash.as_bytes());
        Some(util::hex(hmac::sign(&key, self.text(side)?.as_bytes()).as_ref()))
    }
    pub fn holds(&self, side: Side, token_hash: &str, proof: &str) -> bool {
        let key = hmac::Key::new(hmac::HMAC_SHA256, token_hash.as_bytes());
        match (self.text(side), util::unhex(proof)) {
            (Some(text), Some(proof)) => hmac::verify(&key, text.as_bytes(), &proof).is_ok(),
            _ => false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_proof_fits_one_seat_side_code_party_and_connection() {
        let (a, b, c) = ("a".repeat(32), "b".repeat(32), "c".repeat(32));
        let claim = Claim { code: "7K3M-QX9D", party: &a, friends_nonce: &b, hosts_nonce: &c };
        let (mine, other) = (util::hash_token("mine"), util::hash_token("other"));
        let proof = claim.proof(Side::Friend, &mine).unwrap();
        assert!(claim.holds(Side::Friend, &mine, &proof));
        assert!(!claim.holds(Side::Friend, &other, &proof));
        assert!(!claim.holds(Side::Host, &mine, &proof), "sent back, it proves nothing");
        for wrong in [
            Claim { code: "7K3M-QX9E", ..claim.clone() },
            Claim { party: &b, ..claim.clone() },
            Claim { friends_nonce: &c, ..claim.clone() },
            Claim { hosts_nonce: &b, ..claim.clone() },
        ] {
            assert!(!wrong.holds(Side::Friend, &mine, &proof), "{wrong:?}");
        }
        for bad in ["", "zz", &proof[2..], "żółć"] {
            assert!(!claim.holds(Side::Friend, &mine, bad));
        }
        assert_eq!(Claim { code: "", ..claim.clone() }.proof(Side::Friend, &mine), None);
        assert_eq!(Claim { party: "x\ny", ..claim }.proof(Side::Friend, &mine), None);
    }
}
