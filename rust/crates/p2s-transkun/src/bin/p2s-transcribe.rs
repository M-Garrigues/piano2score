//! p2s-transcribe AUDIO SORTIE.mid [--models DIR] [--int8] [--threads N]
use anyhow::Result;
use std::path::PathBuf;
use std::time::Instant;

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().collect();
    if a.len() < 3 {
        eprintln!("usage : p2s-transcribe AUDIO SORTIE.mid [--models DIR] [--int8] [--threads N] [--hop-s 8]");
        std::process::exit(2);
    }
    let opt = |k: &str| a.iter().position(|x| x == k).map(|i| a[i + 1].clone());
    let dir = PathBuf::from(opt("--models").unwrap_or_else(|| "data/models/onnx".into()));
    let threads: usize = opt("--threads").map(|s| s.parse().unwrap()).unwrap_or(4);
    let int8 = a.iter().any(|x| x == "--int8");
    rayon::ThreadPoolBuilder::new().num_threads(threads).build_global().ok();
    let t0 = Instant::now();
    let mut tk = p2s_transkun::Transkun::load(&dir, int8, threads)?;
    if let Some(h) = opt("--hop-s") {
        tk.fe.conf.hop_s = h.parse()?; // expérimental : 8 = Transkun d'origine
    }
    let t_load = t0.elapsed().as_secs_f64();
    let t1 = Instant::now();
    let au = p2s_transkun::audio::load(&PathBuf::from(&a[1]), tk.fe.conf.fs)?;
    let t_audio = t1.elapsed().as_secs_f64();
    let t2 = Instant::now();
    let notes = tk.transcribe(&au.channels)?;
    let t_tr = t2.elapsed().as_secs_f64();
    p2s_transkun::midi::write(&notes, &PathBuf::from(&a[2]))?;
    let dur = au.channels[0].len() as f64 / au.fs as f64;
    println!("{{\"notes\": {}, \"audio_s\": {:.3}, \"load_s\": {:.3}, \"decode_s\": {:.3}, \"transcribe_s\": {:.3}, \"rtf\": {:.4}}}",
             notes.len(), dur, t_load, t_audio, t_tr, t_tr / dur);
    Ok(())
}
