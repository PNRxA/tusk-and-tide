//! Codes among other words, as friends send them to each other.

/// Letters in each half of a code.
const HALF: usize = 4;

fn is_dash(c: char) -> bool {
    matches!(c, '-' | '\u{2010}'..='\u{2015}' | '_')
}

/// The code out of whatever was pasted: "Join me! 7k3m-qx9d" is as good as the code alone. In capitals, otherwise as it was written.
/// If there is none, all of the text.
///
/// Version 1.4.0 had codes like R-7K3M-QX9D for games that hid everybody's address. What stands behind the R leads elsewhere, so it is
/// not taken for a code.
pub fn code(text: &str) -> String {
    let t: Vec<char> = text.chars().collect();
    let word = |i: usize| t.get(i).is_some_and(char::is_ascii_alphanumeric);
    let half = |i: usize| (i..i + HALF).all(word);
    // Where a code that starts here ends. `last`: without a dash, but with nothing behind it.
    let ends = |i: usize, last: bool| {
        let gap = t.get(i + HALF).is_some_and(|c| if last { *c == ' ' } else { is_dash(*c) });
        let second = i + HALF + usize::from(gap);
        let end = second + HALF;
        let fits = half(i) && (gap || last) && half(second) && if last { !(end..t.len()).any(word) } else { !word(end) };
        fits.then_some(end)
    };
    let marked = |i: usize| i >= 2 && is_dash(t[i - 1]) && word(i - 2) && (i == 2 || !word(i - 3));
    let starts = || (0..t.len()).filter(|i| word(*i) && (*i == 0 || !word(i - 1)) && !marked(*i));
    let found = [false, true].into_iter().find_map(|last| starts().find_map(|i| Some(i..ends(i, last)?)));
    found.map_or_else(|| text.trim().to_uppercase(), |at| t[at].iter().collect::<String>().to_ascii_uppercase())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_code_is_found_in_a_message() {
        for (text, found) in [
            ("7k3m qx9d", "7K3M QX9D"),
            ("Come and join me: 7k3m-qx9d!", "7K3M-QX9D"),
            (" 7K3MQX9D\n", "7K3MQX9D"),
            ("my game is up, code 7K3M-QX9D", "7K3M-QX9D"),
            ("7K3M-QX9D is the code", "7K3M-QX9D"),
            ("the code \u{2014} 7K3M-QX9D", "7K3M-QX9D"),
            ("for you\u{2014}7K3M-QX9D", "7K3M-QX9D"),
            ("-7K3M-QX9D", "7K3M-QX9D"),
            ("", ""),
            (" nothing here to see ", "NOTHING HERE TO SEE"),
            ("7k3", "7K3"),
            ("é 7k3m\u{2013}qx9d é", "7K3M\u{2013}QX9D"),
            ("for 7k3m-qx9d", "7K3M-QX9D"),
            ("r7k3-qx9d", "R7K3-QX9D"),
        ] {
            assert_eq!(code(text), found, "{text}");
        }
    }

    /// However it is typed or pasted, no part of it is tried.
    #[test]
    fn a_marked_code_from_before_is_none() {
        let pasted = [
            "R-7K3M-QX9D",
            "Join me: r-7k3m-qx9d!",
            "R\u{2013}7K3M\u{2013}QX9D",
            "r7k3mqx9d",
            "the code: R7K3MQX9D.",
            "R-7K3M QX9D",
            "R-7K3MQX9D\n",
            "(R-7K3M-QX9D)",
        ];
        for text in pasted {
            for typed in [text.to_string(), code(text)] {
                assert_eq!(crate::online::parse_code(&typed).unwrap_err().code, "online_bad_code", "{text}: {typed}");
            }
        }
        for typed in ["r 7k3m qx9d", "R_7K3M.QX9D", "lilypad:R-7K3M-QX9D"] {
            assert_eq!(crate::online::parse_code(typed).unwrap_err().code, "online_bad_code", "{typed}");
        }
    }
}
