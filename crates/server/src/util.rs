//! Small pure helpers: text sanitising, codes, tokens, dates, rate limiting.
use sha2::{Digest, Sha256};
use std::{
    net::{IpAddr, Ipv6Addr},
    time::{Instant, SystemTime, UNIX_EPOCH},
};
use tt_core::modes;

pub const NAME_MAX: usize = 20;
pub const CHAT_MAX: usize = 240;
pub const EMOTES: [&str; 8] = ["wave", "thanks", "help", "wow", "sad", "laugh", "attack", "defend"];
/// No I, L, O (confusable) and no U/V pair: codes are read aloud.
const CODE_ALPHABET: &[u8] = b"ABCDEFGHJKMNPQRSTWXYZ";

fn invisible(c: char) -> bool {
    c.is_control()
        || matches!(c, '\u{00AD}' | '\u{061C}' | '\u{115F}' | '\u{1160}' | '\u{180E}' | '\u{200B}'..='\u{200F}' | '\u{2028}'..='\u{202E}'
            | '\u{2060}'..='\u{206F}' | '\u{3164}' | '\u{FE00}'..='\u{FE0F}' | '\u{FEFF}' | '\u{FFA0}' | '\u{FFF0}'..='\u{FFFB}' | '\u{E0000}'..='\u{E0FFF}')
}

/// Strip invisible/control characters, collapse whitespace, limit length.
fn clean(s: &str, max: usize) -> String {
    let visible: String = s.chars().take(max * 8).map(|c| if c.is_whitespace() { ' ' } else { c }).filter(|c| !invisible(*c)).collect();
    let joined = visible.split_whitespace().collect::<Vec<_>>().join(" ");
    joined.chars().take(max).collect::<String>().trim_end().to_string()
}

/// Names additionally lose square brackets so they can never inject BBCode.
pub fn clean_name(s: &str) -> String {
    let n = clean(&s.replace(['[', ']'], ""), NAME_MAX);
    if n.is_empty() { "Traveller".into() } else { n }
}

pub fn clean_chat(s: &str) -> String {
    clean(s, CHAT_MAX)
}

/// Seeds are case-insensitive letters, digits and dashes.
pub fn clean_seed(s: &str) -> Option<String> {
    let s: String = s.chars().filter(|c| c.is_ascii_alphanumeric() || *c == '-').take(24).collect::<String>().to_ascii_uppercase();
    (!s.is_empty()).then_some(s)
}

pub fn clean_code(s: &str) -> String {
    s.chars().filter(|c| c.is_ascii_alphanumeric()).take(8).collect::<String>().to_ascii_uppercase()
}

fn random<const N: usize>() -> [u8; N] {
    let mut b = [0u8; N];
    getrandom::fill(&mut b).expect("the operating system has no randomness");
    b
}

pub fn random_letters(n: usize) -> String {
    // Rejection sampling keeps every letter equally likely.
    let limit = 256 - 256 % CODE_ALPHABET.len();
    let mut out = String::with_capacity(n);
    while out.len() < n {
        for b in random::<16>() {
            if (b as usize) < limit && out.len() < n {
                out.push(CODE_ALPHABET[b as usize % CODE_ALPHABET.len()] as char);
            }
        }
    }
    out
}

pub fn new_token() -> String {
    hex(&random::<32>())
}

/// Does this look like one of our tokens?
pub fn is_token(s: &str) -> bool {
    s.len() == 64 && s.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
}

/// Tokens are 256 random bits, so one plain hash is enough to make a leaked save useless for logging in. Seats that
/// are claimed (see `claim`) have a public key there, with which nobody can log in either.
pub fn hash_token(token: &str) -> String {
    hex(&Sha256::digest(token.as_bytes()))
}

/// 128 random bits, for names nobody can guess and for proofs that are good only once.
pub fn new_id() -> String {
    hex(&random::<16>())
}
pub fn is_id(s: &str) -> bool {
    s.len() == 32 && s.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
}

pub fn unhex(s: &str) -> Option<Vec<u8>> {
    let digits: Option<Vec<u8>> = s.chars().map(|c| c.to_digit(16).map(|d| d as u8)).collect();
    digits.filter(|d| d.len().is_multiple_of(2)).map(|d| d.chunks(2).map(|p| p[0] << 4 | p[1]).collect())
}
pub fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}

pub fn unix_now() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0)
}

/// The UTC date, "2026-12-31".
pub fn daily_date(unix: u64) -> String {
    let (y, m, d) = civil(unix / 86_400);
    format!("{y:04}-{m:02}-{d:02}")
}
/// Everyone in the world gets the same seed until midnight UTC.
pub fn daily_seed(unix: u64) -> String {
    format!("{}{}", modes::DAILY, daily_date(unix))
}
/// The same until Sunday midnight UTC.
pub fn weekly_seed(unix: u64) -> String {
    modes::weekly_seed(&iso_week(unix))
}
/// The day or week in a seed the server wrote.
pub fn period_of_seed(seed: &str) -> Option<&str> {
    seed.strip_prefix(modes::DAILY).or_else(|| seed.strip_prefix(modes::WEEKLY))
}

/// The ISO week, "2026-W52": Monday to Sunday, UTC.
pub fn iso_week(unix: u64) -> String {
    modes::week_of((unix / 86_400) as i64)
}

/// Days since 1970-01-01 to a calendar date (Howard Hinnant's algorithm).
fn civil(days: u64) -> (u64, u64, u64) {
    let z = days + 719_468;
    let (era, doe) = (z / 146_097, z % 146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (yoe + era * 400 + u64::from(m <= 2), m, doy - (153 * mp + 2) / 5 + 1)
}

/// What counts as one address: a whole /64 for IPv6, since that is what one household gets.
pub fn ip_key(ip: IpAddr) -> IpAddr {
    match ip.to_canonical() {
        IpAddr::V6(v6) => Ipv6Addr::from_bits(v6.to_bits() & !u128::from(u64::MAX)).into(),
        v4 => v4,
    }
}

/// Token bucket.
pub struct Bucket {
    tokens: f64,
    burst: f64,
    per_sec: f64,
    last: Instant,
}
impl Bucket {
    pub fn new(per_sec: f64, burst: f64) -> Self {
        Bucket { tokens: burst, burst, per_sec, last: Instant::now() }
    }
    pub fn take(&mut self) -> bool {
        let now = Instant::now();
        self.tokens = (self.tokens + (now - self.last).as_secs_f64() * self.per_sec).min(self.burst);
        self.last = now;
        let ok = self.tokens >= 1.0;
        if ok {
            self.tokens -= 1.0;
        }
        ok
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_and_chat_are_sanitised() {
        assert_eq!(clean_name("  Pip\n\u{202E}the   [b]Great[/b] "), "Pip the bGreat/b");
        assert_eq!(clean_name("\u{200B}\t"), "Traveller");
        assert_eq!(clean_name(&"é".repeat(99)).chars().count(), NAME_MAX);
        assert_eq!(clean_chat("a\0b\r\nc"), "ab c");
        assert_eq!(clean_chat(&"x".repeat(100_000)).len(), CHAT_MAX);
        assert_eq!(clean_seed(" my seed! "), Some("MYSEED".into()));
        assert_eq!(clean_seed("!!"), None);
    }

    #[test]
    fn one_household_is_one_address() {
        let k = |s: &str| ip_key(s.parse().unwrap()).to_string();
        assert_eq!(k("2001:db8:1:2:3:4:5:6"), "2001:db8:1:2::");
        assert_eq!((k("192.0.2.7").as_str(), k("::ffff:192.0.2.7").as_str()), ("192.0.2.7", "192.0.2.7"));
    }

    #[test]
    fn dates() {
        assert_eq!(daily_seed(0), "DAILY-1970-01-01");
        assert_eq!(daily_seed(951_782_400), "DAILY-2000-02-29");
        assert_eq!(daily_seed(1_798_675_199), "DAILY-2026-12-30");
        assert_eq!(daily_seed(1_798_675_200), "DAILY-2026-12-31");
    }

    #[test]
    fn weeks() {
        let day = 86_400;
        let sunday = 1_798_675_200 + 3 * day; // 2027-01-03
        for (unix, week) in [
            (0, "1970-W01"),
            (4 * day - 1, "1970-W01"),
            (4 * day, "1970-W02"),
            (951_782_400, "2000-W09"),
            (sunday - 7 * day, "2026-W52"),
            (sunday, "2026-W53"),
            (sunday + day - 1, "2026-W53"),
            (sunday + day, "2027-W01"),
        ] {
            assert_eq!(iso_week(unix), week);
        }
    }

    #[test]
    fn codes_and_buckets() {
        let c = random_letters(5);
        assert!(c.len() == 5 && c.bytes().all(|b| CODE_ALPHABET.contains(&b)));
        let mut b = Bucket::new(0.001, 2.0);
        assert!(b.take() && b.take() && !b.take());
    }
}
