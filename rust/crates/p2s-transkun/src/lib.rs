//! Transkun 2.0 en Rust : audio -> notes -> MIDI, avec les graphes ONNX exportés par
//! `scripts/export_transkun_onnx.py` (transkun_core.onnx, transkun_heads.onnx, constantes du
//! frontal). Reproduit `TransKun.transcribe` (segments 16 s, pas 8 s, fusion des notes).

pub mod audio;
pub mod crf;
pub mod frontend;
pub mod midi;

use anyhow::{Context, Result};
use ort::session::{builder::GraphOptimizationLevel, Session};
use ort::value::Tensor;
use rayon::prelude::*;
use std::collections::BTreeMap;
use std::path::Path;

#[derive(Clone, Debug)]
pub struct Note {
    pub start: f64,
    pub end: f64,
    pub pitch: i32,
    pub velocity: u8,
    pub has_onset: bool,
    pub has_offset: bool,
}

pub struct Transkun {
    pub fe: frontend::Frontend,
    _env: ort::environment::Environment,
    core: Session,
    heads: Session,
}

/// Initialise ONNX Runtime chargé dynamiquement (ORT_DYLIB_PATH, sinon libonnxruntime.so).
pub fn init_ort() -> Result<ort::environment::Environment> {
    let path = std::env::var("ORT_DYLIB_PATH").unwrap_or_else(|_| "libonnxruntime.so".into());
    Ok(ort::init_from(&path)?.with_name("p2s").build()?)
}

impl Transkun {
    pub fn load(dir: &Path, int8: bool, threads: usize) -> Result<Self> {
        let env = init_ort()?;
        let fe = frontend::Frontend::load(dir)?;
        let core_name = if int8 { "transkun_core.int8.onnx" } else { "transkun_core.onnx" };
        let e = |x: ort::Error<ort::session::builder::SessionBuilder>| anyhow::anyhow!(x.to_string());
        let mk = |p: &Path| -> Result<Session> {
            let mut b = Session::builder(&env)?
                .with_optimization_level(GraphOptimizationLevel::Level3).map_err(e)?
                .with_intra_threads(threads).map_err(e)?
                .with_inter_threads(1).map_err(e)?
                .with_memory_pattern(false).map_err(e)?; // même vitesse, pic -300 Mo
            b.commit_from_file(p).with_context(|| format!("chargement {}", p.display()))
        };
        Ok(Self { _env: env.clone(), core: mk(&dir.join(core_name))?, heads: mk(&dir.join("transkun_heads.onnx"))?, fe })
    }

    /// Découpe en segments (rembourrage de segment-pas secondes des deux côtés).
    fn segments(&self, ch: &[Vec<f32>]) -> (Vec<Vec<Vec<f32>>>, Vec<f64>, usize, usize) {
        let c = &self.fe.conf;
        let fs = c.fs as f64;
        let pad = c.segment_s - c.hop_s;
        let npad = (pad * fs).ceil() as usize;
        let n0 = ch[0].len();
        let n = n0 + 2 * npad;
        let step = ((c.hop_s * fs / c.hop as f64).ceil() as usize) * c.hop;
        let seg = (c.segment_s * fs).ceil() as usize;
        let (mut segs, mut begins) = (Vec::new(), Vec::new());
        let mut i = 0;
        while i < n {
            let s: Vec<Vec<f32>> = ch.iter().map(|x| {
                (i..i + seg).map(|k| {
                    if k >= npad && k < npad + n0 && k < n { x[k - npad] } else { 0.0 }
                }).collect()
            }).collect();
            segs.push(s);
            begins.push(i as f64 / fs - pad);
            i += step;
        }
        (segs, begins, step, seg)
    }

    pub fn transcribe(&mut self, ch: &[Vec<f32>]) -> Result<Vec<Note>> {
        let c = self.fe.conf.clone();
        let (segs, begins, step, seg) = self.segments(ch);
        let np = c.pitches.len();
        let mut start_pos = vec![((c.segment_s - c.hop_s) * c.fs as f64 / c.hop as f64).floor() as usize; np];
        let last_frame_idx = (seg as f64 / c.hop as f64).round() as usize;
        let mut by_pitch: BTreeMap<i32, Vec<Note>> = BTreeMap::new();
        let mut order: Vec<i32> = Vec::new(); // ordre d'insertion des hauteurs (dict Python)
        let prof = std::env::var("P2S_PROFILE").is_ok();
        let mut tm = [0f64; 4];
        for (k, sg) in segs.iter().enumerate() {
            let c0 = std::time::Instant::now();
            let feat = self.fe.features(sg);
            let t = self.fe.n_frames(seg);
            tm[0] += c0.elapsed().as_secs_f64();
            let c0 = std::time::Instant::now();
            let input = Tensor::from_array(([1usize, t, c.n_mels, c.n_windows], feat))?;
            let out = self.core.run(ort::inputs!["feat" => input])?;
            let (_, s) = out["S"].try_extract_tensor::<f32>()?;
            let (_, ctx) = out["ctx"].try_extract_tensor::<f32>()?;
            let d = ctx.len() / (np * t);
            tm[1] += c0.elapsed().as_secs_f64();
            let c0 = std::time::Instant::now();
            let tables: Vec<crf::Tables> = (0..np).into_par_iter()
                .map(|p| crf::viterbi(&s[p * t * t..(p + 1) * t * t], t)).collect();
            let intervals: Vec<Vec<(usize, usize)>> =
                tables.iter().zip(&start_pos).map(|(tb, &f)| crf::backtrack(tb, f)).collect();
            let ctx = ctx.to_vec();
            drop(out);
            tm[2] += c0.elapsed().as_secs_f64();
            let c0 = std::time::Instant::now();
            let (events, last_p) = self.notes(&intervals, &ctx, t, d, last_frame_idx)?;
            start_pos = last_p.iter().map(|&v| v.saturating_sub(step / c.hop)).collect();
            merge(events, begins[k], &mut by_pitch, &mut order);
            tm[3] += c0.elapsed().as_secs_f64();
        }
        if prof {
            eprintln!("profil : frontal {:.2} s, réseau {:.2} s, semi-CRF {:.2} s, têtes+notes {:.2} s", tm[0], tm[1], tm[2], tm[3]);
        }
        let mut all = Vec::new();
        for p in &order {
            let v = by_pitch.get_mut(p).unwrap();
            if let Some(l) = v.last_mut() { l.has_offset = true; }
            all.extend(v.iter().cloned());
        }
        let all: Vec<Note> = all.into_iter().filter(|n| n.has_offset).collect();
        Ok(resolve_overlapping(all))
    }

    fn notes(&mut self, iv: &[Vec<(usize, usize)>], ctx: &[f32], t: usize, d: usize,
             last_frame_idx: usize) -> Result<(Vec<Note>, Vec<usize>)> {
        let c = &self.fe.conf;
        let total: usize = iv.iter().map(|v| v.len()).sum();
        if total == 0 {
            return Ok((vec![], vec![0; iv.len()]));
        }
        let mut attr = Vec::with_capacity(total * 3 * d);
        for (p, v) in iv.iter().enumerate() {
            for &(a, b) in v {
                let ca = &ctx[(p * t + a) * d..(p * t + a + 1) * d];
                let cb = &ctx[(p * t + b) * d..(p * t + b + 1) * d];
                attr.extend_from_slice(ca);
                attr.extend_from_slice(cb);
                attr.extend(ca.iter().zip(cb).map(|(x, y)| x * y));
            }
        }
        let input = Tensor::from_array(([total, 3 * d], attr))?;
        let out = self.heads.run(ort::inputs!["attr" => input])?;
        let (_, vel) = out["vel"].try_extract_tensor::<f32>()?;
        let (_, of) = out["of"].try_extract_tensor::<f32>()?;
        let frame_dur = c.hop as f64 / c.fs as f64;
        let (mut notes, mut last_p, mut n) = (Vec::with_capacity(total), Vec::new(), 0usize);
        for (j, &pitch) in c.pitches.iter().enumerate() {
            let (mut last_end, mut cur_last) = (0f64, 0usize);
            for &(a, b) in &iv[j] {
                let vrow = &vel[n * 128..(n + 1) * 128];
                let mut vi = 0;
                for (i, &x) in vrow.iter().enumerate() { if x > vrow[vi] { vi = i; } }
                let o = &of[n * 4..(n + 1) * 4];
                let off0 = ((cb_mean(o[0]) - 0.5) / 0.99).clamp(-0.5, 0.5) as f64;
                let off1 = ((cb_mean(o[1]) - 0.5) / 0.99).clamp(-0.5, 0.5) as f64;
                let has_on = a > 0 || o[2] > 0.0;
                let has_off = b < last_frame_idx || o[3] > 0.0;
                let mut start = (a as f64 + off0) * frame_dur;
                let mut end = (b as f64 + off1) * frame_dur;
                start = start.max(last_end);
                end = end.max(start + 1e-8);
                last_end = end;
                notes.push(Note { start, end, pitch, velocity: vi as u8, has_onset: has_on, has_offset: has_off });
                if has_off { cur_last = b; }
                n += 1;
            }
            last_p.push(cur_last);
        }
        sort_notes(&mut notes);
        Ok((notes, last_p))
    }
}

fn sort_notes(v: &mut [Note]) {
    v.sort_by(|x, y| (x.start, x.end, x.pitch).partial_cmp(&(y.start, y.end, y.pitch)).unwrap());
}

/// Moyenne de la loi de Bernoulli continue (torch.distributions.ContinuousBernoulli), en f32.
fn cb_mean(logit: f32) -> f32 {
    let eps = f32::EPSILON;
    let p = (1.0 / (1.0 + (-logit).exp())).clamp(eps, 1.0 - eps);
    if p <= 0.499 || p >= 0.501 {
        p / (2.0 * p - 1.0) + 1.0 / ((-p).ln_1p() - p.ln())
    } else {
        let x = p - 0.5;
        0.5 + (1.0 / 3.0 + 16.0 / 45.0 * x * x) * x
    }
}

fn merge(events: Vec<Note>, begin: f64, by: &mut BTreeMap<i32, Vec<Note>>, order: &mut Vec<i32>) {
    for mut e in events {
        e.start += begin;
        e.end += begin;
        e.start = e.start.max(0.0);
        e.end = e.end.max(e.start);
        if !by.contains_key(&e.pitch) {
            by.insert(e.pitch, Vec::new());
            order.push(e.pitch);
        }
        let lst = by.get_mut(&e.pitch).unwrap();
        if let Some(last) = lst.last_mut() {
            if e.start < last.end {
                if e.has_onset {
                    *last = e;
                } else {
                    last.has_offset = e.has_offset;
                    last.end = e.end.max(last.end);
                }
                continue;
            }
        }
        if e.has_onset {
            lst.push(e);
        }
    }
}

/// resolveOverlapping de transkun/Data.py.
fn resolve_overlapping(mut v: Vec<Note>) -> Vec<Note> {
    sort_notes(&mut v);
    let mut last: std::collections::HashMap<i32, usize> = Default::default();
    for i in 0..v.len() {
        if let Some(&j) = last.get(&v[i].pitch) {
            if v[j].end > v[i].start {
                v[j].end = v[i].start;
            }
        }
        last.insert(v[i].pitch, i);
    }
    sort_notes(&mut v);
    v.into_iter().filter(|n| n.start < n.end).collect()
}
