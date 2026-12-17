//! p2s-duet performance.mid dossier [--models dir] [--enc-threads n] [--dec-threads n]
use anyhow::Result;
use std::path::PathBuf;

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().collect();
    if a.len() < 3 {
        eprintln!("usage : p2s-duet performance.mid dossier [--models data/models/onnx] [--enc-threads 4] [--dec-threads 2] (plusieurs paires MIDI dossier possibles)");
        std::process::exit(2);
    }
    let opt = |k: &str, d: &str| a.iter().position(|x| x == k).map(|i| a[i + 1].clone()).unwrap_or(d.into());
    let models = PathBuf::from(opt("--models", "data/models/onnx"));
    let et: usize = opt("--enc-threads", "4").parse()?;
    let dt: usize = opt("--dec-threads", "2").parse()?;
    let t = std::time::Instant::now();
    let env = p2s_duet::init_ort()?;
    let mut m = p2s_duet::model::Model::load(&env, &models, et, dt)?;
    eprintln!("chargement {:.2} s", t.elapsed().as_secs_f64());
    let pos: Vec<&String> = {
        let mut v = Vec::new();
        let mut i = 1;
        while i < a.len() {
            if a[i].starts_with("--") { i += 2; } else { v.push(&a[i]); i += 1; }
        }
        v
    };
    for p in pos.chunks(2) {
        let rep = p2s_duet::run(&mut m, &PathBuf::from(p[0]), &PathBuf::from(p[1]))?;
        println!("{} {}", p[0], rep);
    }
    Ok(())
}
