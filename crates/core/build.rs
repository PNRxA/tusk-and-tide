use std::{env, fs, path::{Path, PathBuf}};
fn walk(d: &Path, out: &mut Vec<PathBuf>) {
    for e in fs::read_dir(d).unwrap().flatten() {
        let p = e.path();
        if p.is_dir() { walk(&p, out) } else if p.extension().is_some_and(|x| x == "ron") { out.push(p) }
    }
}
fn main() {
    let root = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap()).join("content");
    println!("cargo:rerun-if-changed={}", root.display());
    let mut files = vec![];
    walk(&root, &mut files);
    files.sort();
    let mut s = String::from("static FILES: &[(&str, &str)] = &[\n");
    for f in files {
        let rel = f.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/");
        s += &format!("({rel:?}, include_str!({:?})),\n", f.display().to_string());
    }
    s += "];\n";
    fs::write(PathBuf::from(env::var("OUT_DIR").unwrap()).join("content_files.rs"), s).unwrap();
}
