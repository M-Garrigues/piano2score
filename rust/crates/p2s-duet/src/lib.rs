//! DuET (Zeng & Wang 2026, code MIT, poids epoch83 CC BY-NC 4.0) sans Python ni PyTorch :
//! MIDI de jeu -> fenêtres (32 s + 8 s d'historique) -> encodeur ONNX -> génération gloutonne
//! contrainte (décodeur ONNX pas à pas, cache KV) -> jetons -> assemblage de la partition
//! (mesures, chiffrages, armures, voix) + prédictions de gravure par trame.
//! Même algorithme que `duet.pipeline.DuET.transcribe` ; la gravure lisible (MusicXML,
//! `duet.readable`) reste en Python (phase 4).

pub mod features;
pub mod midi;
pub mod model;

use anyhow::{bail, Result};
use model::{Model, W};
use serde::Serialize;
use std::collections::HashMap;
use std::path::Path;

pub const CORE: f64 = 32.0;
pub const MAX_NOTES: usize = 4096;

#[derive(Serialize, Clone)]
pub struct Record {
    pub input_id: usize,
    pub pitch: i64,
    pub bar: i64,
    pub row: [i64; W],
}

/// Initialise ONNX Runtime chargé dynamiquement (ORT_DYLIB_PATH, sinon libonnxruntime.so).
pub fn init_ort() -> Result<ort::environment::Environment> {
    let path = std::env::var("ORT_DYLIB_PATH").unwrap_or_else(|_| "libonnxruntime.so".into());
    Ok(ort::init_from(&path)?.with_name("p2s-duet").build()?)
}

/// Fenêtres de 32 s ; historique (8 s) imposé en préfixe ; numéros de mesure relatifs à l'ancre.
/// Renvoie aussi les sorties d'encodeur par fenêtre (réutilisées par `frames`).
pub fn transcribe(m: &mut Model, d: &midi::Perf, cache: &mut HashMap<u64, model::Encoded>) -> Result<Vec<Record>> {
    let on = &d.onset;
    let max_on = on.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let nwin = ((max_on + CORE) / CORE).ceil() as usize;
    let bo = m.codec.bar_offset;
    let mut records: Vec<Record> = Vec::new();
    let mut committed: HashMap<usize, Record> = HashMap::new();
    for k in 0..nwin {
        let start = k as f64 * CORE;
        if !on.iter().any(|&t| t >= start && t < start + CORE) {
            continue;
        }
        let w = features::build_window(d, start);
        let history: Vec<usize> = w.ids.iter().cloned().filter(|&i| on[i] < start).collect();
        if history.iter().any(|i| !committed.contains_key(i)) {
            bail!("Missing generated history note.");
        }
        let anchor = if !history.is_empty() {
            history.iter().map(|i| committed[i].bar).min().unwrap()
        } else {
            records.iter().map(|r| r.bar).max().unwrap_or(0)
        };
        let owned: Vec<usize> = w.ids.iter().cloned().filter(|&i| on[i] >= start).collect();
        if w.ids.len() > MAX_NOTES {
            bail!("Window {k} exceeds the {MAX_NOTES}-note limit; no notes were truncated.");
        }
        let mut prefix = Vec::new();
        for i in &history {
            let mut row = committed[i].row;
            row[0] = committed[i].bar - anchor + bo;
            if !(0..m.codec.sizes[0] as i64).contains(&row[0]) {
                bail!("History exceeds relative bar vocabulary.");
            }
            prefix.push(row);
        }
        let mut e = m.encode(&w)?;
        let pred = m.generate(&w, &e, &prefix, anchor)?;
        e.ckv.clear(); // K/V de cross-attention (≈ 65 Mo par fenêtre) : inutiles à la gravure
        cache.insert(start.to_bits(), e);
        for (i, row) in owned.iter().zip(&pred[prefix.len()..]) {
            let r = Record { input_id: *i, pitch: d.pitch[*i], bar: row[0] - bo + anchor, row: *row };
            committed.insert(*i, r.clone());
            records.push(r);
        }
    }
    if committed.len() != on.len() {
        bail!("Full-piece input coverage is incomplete.");
    }
    Ok(records)
}

/// predict_engraving_frames : [temps, p_fond, p_temps, p_premier, p_tout_temps, cos, sin, phase]
pub fn frames(m: &mut Model, d: &midi::Perf, cache: &mut HashMap<u64, model::Encoded>) -> Result<Vec<[f64; 8]>> {
    let end = d.duration_sec;
    let mut table = Vec::new();
    let nwin = (end / CORE).ceil() as usize;
    for k in 0..nwin {
        let start = k as f64 * CORE;
        let w = features::build_window(d, start);
        if !cache.contains_key(&start.to_bits()) {
            let e = m.encode(&w)?;
            cache.insert(start.to_bits(), e);
        }
        let e = &cache[&start.to_bits()];
        for j in 0..w.nf {
            let tick = ((w.left + j as f64 / 50.0) * 50.0).round_ties_even();
            let t = tick / 50.0;
            if !(t >= start && t < start + CORE && t < end && w.frame_valid[j]) {
                continue;
            }
            let p = &e.beat_prob[3 * j..3 * j + 3];
            let (c, s) = (e.phase[2 * j], e.phase[2 * j + 1]);
            let ang = (s.atan2(c) / (2.0 * std::f64::consts::PI) as f32).rem_euclid(1.0);
            table.push([t, p[0] as f64, p[1] as f64, p[2] as f64, (p[1] + p[2]) as f64, c as f64, s as f64, ang as f64]);
        }
    }
    Ok(table)
}

#[derive(Serialize)]
pub struct ScoreOut {
    pub notes: Vec<[f64; 4]>, // hauteur, attaque (noires), durée (noires), portée
    pub bar_starts: Vec<f64>,
    pub bar_lengths: Vec<f64>,
    pub meters: Vec<String>,
    pub voices: Vec<i64>,
    pub keys: Vec<i64>,
    pub inherited_empty_bars: usize,
    pub bar_metadata_conflicts: usize,
}

/// assemble_records : métadonnées de mesure par vote majoritaire parmi les longueurs qui
/// contiennent toutes les attaques de la mesure ; mesures vides héritées.
pub fn assemble(c: &model::Codec, recs: &[Record]) -> Result<ScoreOut> {
    if recs.is_empty() {
        bail!("No note records");
    }
    let den = [1i64, 2, 4, 8, 16, 32, 64];
    let onset_tick: Vec<i64> = recs.iter().map(|r| r.row[1] * 480 + c.fraction_ticks[r.row[2] as usize]).collect();
    let meta = |r: &Record| (c.bar_length_ticks[r.row[5] as usize], r.row[6] + 1, den[r.row[7] as usize], r.row[8] - 7);
    let bars: Vec<i64> = recs.iter().map(|r| r.bar).collect();
    if bars.iter().any(|&b| b < 0 || b > 100000) {
        bail!("Invalid whole-piece bar number");
    }
    let mut ub = bars.clone();
    ub.sort();
    ub.dedup();
    let mut info: HashMap<i64, (i64, i64, i64, i64)> = HashMap::new();
    let mut conflicts = 0;
    for &b in &ub {
        let ii: Vec<usize> = (0..recs.len()).filter(|&i| bars[i] == b).collect();
        let needed = ii.iter().map(|&i| onset_tick[i]).max().unwrap();
        let cand: Vec<_> = ii.iter().map(|&i| meta(&recs[i])).filter(|m| m.0 > needed).collect();
        if cand.is_empty() {
            bail!("No predicted bar length contains all its notes");
        }
        let mut all: Vec<_> = ii.iter().map(|&i| meta(&recs[i])).collect();
        all.sort();
        all.dedup();
        conflicts += (all.len() > 1) as usize;
        // Counter.most_common(1) : plus fréquent, premier rencontré en cas d'égalité
        let mut order: Vec<((i64, i64, i64, i64), usize)> = Vec::new();
        for m in cand {
            match order.iter_mut().find(|x| x.0 == m) {
                Some(x) => x.1 += 1,
                None => order.push((m, 1)),
            }
        }
        let mut best = 0;
        for k in 1..order.len() {
            if order[k].1 > order[best].1 {
                best = k;
            }
        }
        info.insert(b, order[best].0);
    }
    let (mut starts, mut lengths, mut meters, mut keys) = (vec![], vec![], vec![], vec![]);
    let (mut tick, mut inherited) = (0i64, 0usize);
    let mut last = info[&ub[0]];
    for b in 0..=*ub.last().unwrap() {
        let (l, n, d, k) = if let Some(&m) = info.get(&b) {
            last = m;
            m
        } else {
            inherited += 1;
            let (_, n, d, k) = last;
            ((480.0 * 4.0 * n as f64 / d as f64).round_ties_even() as i64, n, d, k)
        };
        starts.push(tick);
        lengths.push(l);
        meters.push(format!("{n}/{d}"));
        keys.push(k);
        tick += l;
    }
    let notes = recs
        .iter()
        .enumerate()
        .map(|(i, r)| {
            let on = starts[r.bar as usize] + onset_tick[i];
            [r.pitch as f64, on as f64 / 480.0, c.duration_ticks[r.row[3] as usize] as f64 / 480.0, r.row[4] as f64]
        })
        .collect();
    Ok(ScoreOut {
        notes,
        bar_starts: starts.iter().map(|&x| x as f64 / 480.0).collect(),
        bar_lengths: lengths.iter().map(|&x| x as f64 / 480.0).collect(),
        meters,
        voices: recs.iter().map(|r| r.row[9]).collect(),
        keys,
        inherited_empty_bars: inherited,
        bar_metadata_conflicts: conflicts,
    })
}

/// MIDI -> dossier : notes.json (jetons, même format que DuET), score.json (assemblage),
/// frames.json (prédictions de gravure), report.json (temps, pas).
pub fn run(m: &mut Model, midi_path: &Path, out: &Path) -> Result<serde_json::Value> {
    std::fs::create_dir_all(out)?;
    let t0 = std::time::Instant::now();
    let d = midi::read(midi_path)?;
    let mut cache = HashMap::new();
    let (s0, e0, d0) = (m.steps, m.enc_s, m.dec_s);
    let recs = transcribe(m, &d, &mut cache)?;
    let t_gen = t0.elapsed().as_secs_f64();
    let sc = assemble(&m.codec, &recs)?;
    let fr = frames(m, &d, &mut cache)?;
    std::fs::write(out.join("notes.json"), serde_json::to_string(&recs)? + "\n")?;
    std::fs::write(out.join("score.json"), serde_json::to_string(&sc)?)?;
    std::fs::write(out.join("frames.json"), serde_json::to_string(&fr)?)?;
    let rep = serde_json::json!({
        "notes": recs.len(), "steps": m.steps - s0, "windows": cache.len(),
        "generate_s": t_gen, "total_s": t0.elapsed().as_secs_f64(),
        "encoder_s": m.enc_s - e0, "decoder_s": m.dec_s - d0,
        "weights_sha256": m.codec.weights_sha256,
    });
    std::fs::write(out.join("report.json"), serde_json::to_string_pretty(&rep)?)?;
    Ok(rep)
}
