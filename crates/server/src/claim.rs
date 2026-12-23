//! Coming back to a seat in a party that has moved.
//!
//! A game at home has another online code every time, so a friend who comes back on another day cannot tell from the code whose
//! game it is. Both sides prove who they are, with Ed25519 signatures, and nobody learns anything they could use:
//!
//! - The party has a key pair of its own. The public half is its lasting name, which everybody at the door hears; the private one is in
//!   the host's save. So nobody else can say that a game is this one.
//! - A friend has a key pair for each party. The public half is in the save, with the seat. So whoever gets hold of a save can go on with
//!   the run, as they have to, but cannot take the friends' seats. No token is worth anything here, see `Hub::sign_in`.
//! - Each side adds a random number of its own, so that a signature is good for one connection only.
//! - Both name the host whom the friend is connected to, each as they know it themselves, by Lilypad's public key of the host. A stranger
//!   who passes everything on between the two has another key, so the signatures fit neither. The code would not do: the Lilypad server
//!   knows it, and it can change. Never ask the other side for this key.
//!
//! The host proves itself first. A wrong proof ends the connection on both sides; it never leads to a new seat.
use crate::util;
use ring::signature::{ED25519, Ed25519KeyPair, KeyPair, UnparsedPublicKey};
use tt_core::protocol::PROTOCOL_VERSION;

/// The public key of a host on Lilypad.
pub type HostId = [u8; 32];

/// What a wrong proof is answered with, and what players are told.
pub const WRONG: (&str, &str) = ("online_wrong_party", "That game is not the one it says it is. Ask your friend for the code again.");

/// What both sides have to agree on.
#[derive(Clone, Debug)]
pub struct Claim<'a> {
    pub host: &'a HostId,
    /// The public key of the party.
    pub party: &'a str,
    pub friends_nonce: &'a str,
    pub hosts_nonce: &'a str,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Side {
    Friend,
    Host,
}

/// The private half of a new pair, 64 hex digits.
pub fn new_key() -> String {
    util::new_token()
}
/// Can this be half of a pair?
pub fn is_key(s: &str) -> bool {
    util::is_token(s)
}
fn pair(private: &str) -> Option<Ed25519KeyPair> {
    Ed25519KeyPair::from_seed_unchecked(&util::unhex(private).filter(|_| is_key(private))?).ok()
}
pub fn public(private: &str) -> Option<String> {
    Some(util::hex(pair(private)?.public_key().as_ref()))
}

impl Claim<'_> {
    fn text(&self, side: Side) -> Option<String> {
        // Each of them has one shape, so no two claims have the same text.
        let sound = is_key(self.party) && util::is_id(self.friends_nonce) && util::is_id(self.hosts_nonce);
        sound.then(|| {
            format!(
                "tusk-and-tide seat, protocol {PROTOCOL_VERSION}\n{side:?}\n{}\n{}\n{}\n{}",
                util::hex(self.host),
                self.party,
                self.friends_nonce,
                self.hosts_nonce
            )
        })
    }
    /// `None`: the other side has sent nonsense.
    pub fn sign(&self, side: Side, private: &str) -> Option<String> {
        Some(util::hex(pair(private)?.sign(self.text(side)?.as_bytes()).as_ref()))
    }
    pub fn holds(&self, side: Side, public: &str, proof: &str) -> bool {
        match (self.text(side), util::unhex(public), util::unhex(proof)) {
            (Some(text), Some(key), Some(proof)) => UnparsedPublicKey::new(&ED25519, key).verify(text.as_bytes(), &proof).is_ok(),
            _ => false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_proof_fits_one_seat_side_host_party_and_connection() {
        let (b, c) = ("b".repeat(32), "c".repeat(32));
        let (mine, other) = (new_key(), new_key());
        let (party, other_party) = (public(&new_key()).unwrap(), public(&other).unwrap());
        let claim = Claim { host: &[7; 32], party: &party, friends_nonce: &b, hosts_nonce: &c };
        let me = public(&mine).unwrap();
        let proof = claim.sign(Side::Friend, &mine).unwrap();
        assert!(claim.holds(Side::Friend, &me, &proof));
        assert!(!claim.holds(Side::Friend, &public(&other).unwrap(), &proof));
        assert!(!claim.holds(Side::Host, &me, &proof), "sent back, it proves nothing");
        let forged = claim.sign(Side::Friend, &me).unwrap();
        assert!(!claim.holds(Side::Friend, &me, &forged), "what the save holds is not enough");
        for wrong in [
            Claim { host: &[0; 32], ..claim.clone() },
            Claim { party: &other_party, ..claim.clone() },
            Claim { friends_nonce: &c, ..claim.clone() },
            Claim { hosts_nonce: &b, ..claim.clone() },
        ] {
            assert!(!wrong.holds(Side::Friend, &me, &proof), "{wrong:?}");
        }
        for bad in ["", "zz", &proof[2..], "żółć"] {
            assert!(!claim.holds(Side::Friend, &me, bad));
            assert!(!claim.holds(Side::Friend, bad, &proof));
        }
        assert_eq!(Claim { party: "x\ny", ..claim }.sign(Side::Friend, &mine), None);
    }
}
