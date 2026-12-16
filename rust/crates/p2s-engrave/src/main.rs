//! p2s-engrave SCORE.musicxml SORTIE_DIR : vérifie que Verovio est appelable depuis Rust
//! (SVG par page + PDF via svg2pdf), et mesure le temps. Pas encore branché à la chaîne.
use std::time::Instant;
use verovio::Toolkit;

fn main() -> anyhow::Result<()> {
    let a: Vec<String> = std::env::args().collect();
    let xml = std::fs::read_to_string(&a[1])?;
    let out = std::path::PathBuf::from(&a[2]);
    std::fs::create_dir_all(&out)?;
    let t0 = Instant::now();
    let mut tk = Toolkit::new();
    tk.set_options(r#"{"pageWidth": 2100, "pageHeight": 2970, "scale": 40, "adjustPageHeight": false}"#)?;
    tk.load_data(&xml)?;
    let pages = tk.page_count();
    for p in 1..=pages {
        std::fs::write(out.join(format!("page-{p}.svg")), tk.render_to_svg(p)?)?;
    }
    let t_svg = t0.elapsed().as_secs_f64();
    let pdf = tk.render_to_pdf_all_pages()?;
    std::fs::write(out.join("score.pdf"), pdf)?;
    println!("{{\"verovio\": \"{}\", \"pages\": {pages}, \"svg_s\": {t_svg:.3}, \"total_s\": {:.3}}}",
             tk.version(), t0.elapsed().as_secs_f64());
    Ok(())
}
