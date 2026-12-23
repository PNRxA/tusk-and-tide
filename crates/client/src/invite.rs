//! What friends type to join a game: a Lilypad code, marked if the game may only be joined by way of the relay. The only place that knows
//! what the mark looks like.
//!
//! A guest's game sends its internet address to the host's as soon as the two are connected, even if the host's is relay only, so it has to
//! know before that. The mark is an R in front: nobody has a whole code before it. The letters behind it are others than those of the
//! code itself. Whoever leaves the R out, or has a version of the game that does so by itself (1.3 and before, when a code is pasted),
//! finds no game then, instead of joining with their address on show.
use crate::online::Problem;
use lilypad::{Code, Error};
use std::{fmt, str::FromStr};

const MARK: char = 'R';
/// Those of `lilypad::Code`, in its order.
const LETTERS: &[u8; 32] = b"0123456789ABCDEFGHJKMNPQRSTVWXYZ";
const LEN: usize = 8;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Invite {
    pub code: Code,
    /// Whoever joins with it must not connect directly.
    pub relay_only: bool,
}

/// From the code to what stands behind the mark, and back. No letter stays the same.
fn other(code: Code) -> Code {
    let swap = |c: char| LETTERS.iter().position(|l| char::from(*l) == c).map_or(c, |i| LETTERS[i ^ 16].into());
    code.to_string().chars().map(swap).collect::<String>().parse().expect("letters of a code")
}
fn is_gap(c: char) -> bool {
    c.is_whitespace() || is_dash(c) || c == '.'
}
fn is_dash(c: char) -> bool {
    matches!(c, '-' | '\u{2010}'..='\u{2015}' | '_')
}

impl fmt::Display for Invite {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        if self.relay_only { write!(f, "{MARK}-{}", other(self.code)) } else { self.code.fmt(f) }
    }
}
impl FromStr for Invite {
    type Err = Problem;
    /// As forgiving as Lilypad: case, spaces and dashes do not matter.
    fn from_str(typed: &str) -> Result<Invite, Problem> {
        let letters: String = typed.chars().filter(|c| !is_gap(*c)).collect();
        // One more than a code has, so neither can be taken for the other.
        let marked = letters.strip_prefix([MARK, MARK.to_ascii_lowercase()]).filter(|rest| rest.chars().count() == LEN);
        let code = marked.unwrap_or(&letters).parse::<Code>().map_err(|e| match e {
            Error::BadCode => Problem { text: "That is not a valid code. Codes look like 7K3M-QX9D or R-7K3M-QX9D.".into(), ..e.into() },
            e => e.into(),
        })?;
        Ok(match marked {
            Some(_) => Invite { code: other(code), relay_only: true },
            None => Invite { code, relay_only: false },
        })
    }
}

/// The code out of whatever was pasted: "Join me! 7k3m-qx9d" is as good as the code alone. In capitals, otherwise as it was written.
/// If there is none, all of the text.
pub fn find(text: &str) -> String {
    let t: Vec<char> = text.chars().collect();
    let word = |i: usize| t.get(i).is_some_and(char::is_ascii_alphanumeric);
    let four = |i: usize| (i..i + LEN / 2).all(word);
    // Where a code that starts here ends. `last`: without a dash, but with nothing behind it.
    let ends = |i: usize, last: bool| {
        let gap = t.get(i + LEN / 2).is_some_and(|c| if last { *c == ' ' } else { is_dash(*c) });
        let second = i + LEN / 2 + usize::from(gap);
        let end = second + LEN / 2;
        let fits = four(i) && (gap || last) && four(second) && if last { !(end..t.len()).any(word) } else { !word(end) };
        fits.then_some(end)
    };
    let marked = |i: usize, last: bool| {
        let gaps = t.get(i + 1..)?.iter().take_while(|c| is_gap(**c)).count();
        t[i].eq_ignore_ascii_case(&MARK).then(|| ends(i + 1 + gaps, last))?
    };
    let starts = || (0..t.len()).filter(|i| word(*i) && (*i == 0 || !word(i - 1)));
    let found = [false, true].into_iter().find_map(|last| starts().find_map(|i| Some(i..marked(i, last).or_else(|| ends(i, last))?)));
    found.map_or_else(|| text.trim().to_uppercase(), |at| t[at].iter().collect::<String>().to_ascii_uppercase())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn read(s: &str) -> Invite {
        s.parse().unwrap()
    }

    #[test]
    fn a_marked_code_is_read_however_it_is_typed() {
        let plain = read("7K3M-QX9D");
        assert!(!plain.relay_only);
        assert_eq!(plain.to_string(), "7K3M-QX9D");
        let marked = Invite { relay_only: true, ..plain };
        let shown = marked.to_string();
        assert_eq!(shown, "R-Q3K4-7DSX");
        for typed in ["R-Q3K4-7DSX", "rq3k47dsx", " r q3k4 7dsx\n", "R–Q3K4–7DSX", "R_Q3K4.7DSX", "RQ3K4-7DSX"] {
            assert_eq!(read(typed), marked, "{typed}");
        }
        // The letters that people mix up, and a code that has an R itself.
        assert_eq!(read("r-oil1-uuuu"), read("R-0111-VVVV"));
        assert_eq!(read("R7K3-QX9D"), Invite { code: "R7K3-QX9D".parse().unwrap(), relay_only: false });
        assert!(read("R-R7K3-QX9D").relay_only);
        for bad in ["", "R", "R-7K3", "R-7K3M-QX9DX", "RR-7K3M-QX9D", "X-7K3M-QX9D", "7K3M-QX9D-R", "R-7K3M-QX9!", "R:7K3M-QX9D", "é-7K3M-QX9D"] {
            let p = bad.parse::<Invite>().unwrap_err();
            assert!(p.code == "online_bad_code" && p.text.contains("R-7K3M"), "{bad}");
        }
    }

    /// Whoever types the first eight letters, or all but the mark, gets some other code, and with that no host to connect to.
    #[test]
    fn no_part_of_a_marked_code_leads_to_the_game() {
        for i in 0..2000u32 {
            let mut hash = [0; 32];
            hash[..4].copy_from_slice(&i.wrapping_mul(0x9E37_79B9).to_le_bytes());
            hash[4] = i as u8;
            let code = Code::from_hash(&hash);
            let shown = Invite { code, relay_only: true }.to_string();
            assert_eq!(read(&shown), Invite { code, relay_only: true });
            let letters: Vec<char> = shown.chars().filter(|c| *c != '-').collect();
            assert_eq!(letters.len(), 9);
            for part in letters.windows(8) {
                assert_ne!(part.iter().collect::<String>().parse::<Code>().unwrap(), code, "{shown}");
            }
            // What version 1.3 takes it for: nothing at all.
            assert!(shown.parse::<Code>().is_err());
        }
    }

    #[test]
    fn a_code_is_found_in_a_message() {
        for (text, code) in [
            ("7k3m qx9d", "7K3M QX9D"),
            ("Come and join me: 7k3m-qx9d!", "7K3M-QX9D"),
            (" 7K3MQX9D\n", "7K3MQX9D"),
            ("my game is up, code 7K3M-QX9D", "7K3M-QX9D"),
            ("7K3M-QX9D is the code", "7K3M-QX9D"),
            ("", ""),
            (" nothing here to see ", "NOTHING HERE TO SEE"),
            ("7k3", "7K3"),
            ("é 7k3m–qx9d é", "7K3M–QX9D"),
            // Never without its mark.
            ("r-7k3m-qx9d", "R-7K3M-QX9D"),
            ("Come and join me: r-7k3m-qx9d!", "R-7K3M-QX9D"),
            ("(R 7K3M-QX9D)", "R 7K3M-QX9D"),
            ("the code: r7k3mqx9d.", "R7K3MQX9D"),
            ("the code: R–7K3M QX9D", "R–7K3M QX9D"),
            ("R - 7K3M-QX9D now", "R - 7K3M-QX9D"),
            // An R that belongs to something else.
            ("for 7k3m-qx9d", "7K3M-QX9D"),
            ("r7k3-qx9d", "R7K3-QX9D"),
            ("r", "R"),
        ] {
            assert_eq!(find(text), code, "{text}");
        }
    }
}
