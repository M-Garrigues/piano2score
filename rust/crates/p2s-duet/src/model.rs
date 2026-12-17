//! Encodeur et pas de décodeur ONNX (scripts/export_duet_onnx.py), boucle gloutonne et
//! contrainte de décodage comme `DuETModel.generate_rows` / `constrain`.

use crate::features::{Window, NFEAT};
use anyhow::{Context, Result};
use ort::session::{builder::GraphOptimizationLevel, Session, SessionInputValue};
use ort::value::{Tensor, TensorRef};
use serde::Deserialize;
use std::borrow::Cow;
use std::path::Path;

pub const W: usize = 11;
const H: usize = 8; // têtes
const HD: usize = 64; // dimension par tête
const TAU: f32 = 0.02;

#[derive(Deserialize, Clone)]
pub struct Codec {
    pub sizes: Vec<usize>,
    pub bar_offset: i64,
    pub bar_length_ticks: Vec<i64>,
    pub duration_ticks: Vec<i64>,
    pub fraction_ticks: Vec<i64>,
    pub weights_sha256: String,
}

/// Sorties de l'encodeur pour une fenêtre
pub struct Encoded {
    pub ckv: Vec<(Vec<usize>, Vec<f32>)>, // ck0, cv0, ck1, ... (forme, données)
    pub note_valid: (usize, Vec<bool>),
    pub frame_valid: (usize, Vec<bool>),
    pub beat_prob: Vec<f32>, // [F, 3]
    pub phase: Vec<f32>,     // [F, 2]
}

pub struct Model {
    pub codec: Codec,
    enc: Session,
    dec: Session,
    pub steps: usize,
    pub enc_s: f64,
    pub dec_s: f64,
}

fn ee<T>(x: ort::Error<T>) -> anyhow::Error {
    anyhow::anyhow!(x.to_string())
}

impl Model {
    pub fn load(env: &ort::environment::Environment, dir: &Path, enc_threads: usize, dec_threads: usize) -> Result<Self> {
        let codec: Codec = serde_json::from_str(&std::fs::read_to_string(dir.join("duet_codec.json"))?)?;
        let mk = |p: &Path, th: usize| -> Result<Session> {
            let mut b = Session::builder(env)?
                .with_optimization_level(GraphOptimizationLevel::Level3).map_err(ee)?
                .with_intra_threads(th).map_err(ee)?
                .with_inter_threads(1).map_err(ee)?
                .with_memory_pattern(false).map_err(ee)?;
            b.commit_from_file(p).with_context(|| format!("chargement {}", p.display()))
        };
        Ok(Self {
            enc: mk(&dir.join("duet_encoder.onnx"), enc_threads)?,
            dec: mk(&dir.join("duet_decoder_step.onnx"), dec_threads)?,
            codec,
            steps: 0,
            enc_s: 0.0,
            dec_s: 0.0,
        })
    }

    pub fn encode(&mut self, w: &Window) -> Result<Encoded> {
        let t0 = std::time::Instant::now();
        let (nf, n) = (w.nf, w.ids.len());
        let f32t = |s: Vec<usize>, v: &[f32]| Tensor::from_array((s, v.to_vec()));
        let bt = |s: Vec<usize>, v: &[bool]| Tensor::from_array((s, v.to_vec()));
        let out = self.enc.run(ort::inputs![
            "roll" => f32t(vec![1, NFEAT, nf], &w.roll)?,
            "frame_times_rel" => f32t(vec![1, nf], &w.frame_times_rel)?,
            "frame_valid" => bt(vec![1, nf], &w.frame_valid)?,
            "frame_is_context" => bt(vec![1, nf], &w.frame_is_context)?,
            "note_pitch" => Tensor::from_array((vec![1, n], w.note_pitch.clone()))?,
            "note_onset_rel" => f32t(vec![1, n], &w.note_onset_rel)?,
            "note_duration_sec" => f32t(vec![1, n], &w.note_duration_sec)?,
            "note_velocity" => f32t(vec![1, n], &w.note_velocity)?,
            "note_masked" => bt(vec![1, n], &vec![false; n])?,
            "note_mask" => bt(vec![1, n], &vec![true; n])?,
            "note_is_context" => bt(vec![1, n], &w.note_is_context)?,
        ])?;
        let mut ckv = Vec::new();
        for j in 0..8 {
            for a in ["ck", "cv"] {
                let (s, d) = out[format!("{a}{j}").as_str()].try_extract_tensor::<f32>()?;
                ckv.push((s.iter().map(|&x| x as usize).collect(), d.to_vec()));
            }
        }
        let bv = |k: &str| -> Result<(usize, Vec<bool>)> {
            let (s, d) = out[k].try_extract_tensor::<bool>()?;
            Ok((s[1] as usize, d.to_vec()))
        };
        let r = Encoded {
            note_valid: bv("note_valid")?,
            frame_valid: bv("frame_valid_m")?,
            beat_prob: out["beat_prob"].try_extract_tensor::<f32>()?.1.to_vec(),
            phase: out["phase"].try_extract_tensor::<f32>()?.1.to_vec(),
            ckv,
        };
        drop(out);
        self.enc_s += t0.elapsed().as_secs_f64();
        Ok(r)
    }

    /// DuETModel.constrain : argmax par champ sous contraintes (mesure >= ancre, longueur de
    /// mesure > 0, position dans la mesure, durée nulle seulement pour les appoggiatures).
    pub fn constrain(&self, logits: &[f32], anchor: i64) -> [i64; W] {
        let c = &self.codec;
        let mut b = 0;
        let mut sc: Vec<Vec<f32>> = Vec::with_capacity(W);
        for &n in &c.sizes {
            sc.push(logits[b..b + n].to_vec());
            b += n;
        }
        for (i, v) in sc[0].iter_mut().enumerate() {
            if (i as i64) - c.bar_offset + anchor < 0 {
                *v = f32::NEG_INFINITY;
            }
        }
        for (i, v) in sc[5].iter_mut().enumerate() {
            if c.bar_length_ticks[i] <= 0 {
                *v = f32::NEG_INFINITY;
            }
        }
        let mut row = [0i64; W];
        for (j, v) in sc.iter().enumerate() {
            row[j] = argmax(v) as i64;
        }
        let length = c.bar_length_ticks[row[5] as usize];
        let nfr = c.fraction_ticks.len();
        let mut joint = vec![0f32; 64 * nfr];
        for q in 0..64 {
            for f in 0..nfr {
                joint[q * nfr + f] = if (q as i64) * 480 + c.fraction_ticks[f] >= length {
                    f32::NEG_INFINITY
                } else {
                    sc[1][q] + sc[2][f]
                };
            }
        }
        let best = argmax(&joint);
        row[1] = (best / nfr) as i64;
        row[2] = (best % nfr) as i64;
        if row[10] != 0 {
            row[3] = 0;
        } else {
            sc[3][0] = f32::NEG_INFINITY;
            row[3] = argmax(&sc[3]) as i64;
        }
        row
    }

    /// generate_rows : préfixe imposé (notes d'historique), puis génération gloutonne.
    pub fn generate(&mut self, w: &Window, e: &Encoded, prefix: &[[i64; W]], anchor: i64) -> Result<Vec<[i64; W]>> {
        let t0 = std::time::Instant::now();
        let n = w.ids.len();
        let mut fixed: Vec<(String, SessionInputValue)> = Vec::new();
        fixed.push(("note_valid".into(), Tensor::from_array((vec![1, e.note_valid.0], e.note_valid.1.clone()))?.into()));
        fixed.push(("frame_valid".into(), Tensor::from_array((vec![1, e.frame_valid.0], e.frame_valid.1.clone()))?.into()));
        for j in 0..8 {
            for (k, a) in ["ck", "cv"].iter().enumerate() {
                let (s, d) = &e.ckv[2 * j + k];
                fixed.push((format!("{a}{j}"), TensorRef::from_array_view((s.clone(), d.as_slice()))?.into()));
            }
        }
        let mut kbuf = vec![vec![0f32; n.max(1) * H * HD]; 8];
        let mut vbuf = kbuf.clone();
        let mut rows: Vec<[i64; W]> = Vec::with_capacity(n);
        let names_k: Vec<String> = (0..8).map(|j| format!("past_k{j}")).collect();
        let names_v: Vec<String> = (0..8).map(|j| format!("past_v{j}")).collect();
        for i in 0..n {
            let (ids, known): ([i64; W], [f32; W]) = if i == 0 {
                ([0; W], [0.0; W])
            } else {
                (rows[i - 1], [1.0; W])
            };
            let p = w.note_pitch[i];
            let on = w.note_onset_rel[i];
            let mut inp: Vec<(Cow<str>, SessionInputValue)> = Vec::with_capacity(34);
            for (k, v) in fixed.iter() {
                inp.push((Cow::Borrowed(k.as_str()), clone_ref(v)));
            }
            inp.push(("ids".into(), Tensor::from_array((vec![1, 1, W], ids.to_vec()))?.into()));
            inp.push(("known".into(), Tensor::from_array((vec![1, 1, W], known.to_vec()))?.into()));
            inp.push(("context".into(), Tensor::from_array((vec![1, 1], vec![(i < prefix.len()) as i64]))?.into()));
            inp.push(("first".into(), Tensor::from_array((Vec::<usize>::new(), vec![if i == 0 { 1f32 } else { 0.0 }]))?.into()));
            inp.push(("pitch_id".into(), Tensor::from_array((vec![1, 1], vec![p]))?.into()));
            inp.push(("position".into(), Tensor::from_array((vec![1, 1], vec![i as f32]))?.into()));
            inp.push(("q_note".into(), Tensor::from_array((vec![1, 1, 3], vec![on, p as f32 - 60.0, 1.0]))?.into()));
            inp.push(("q_frame".into(), Tensor::from_array((vec![1, 1], vec![on / TAU]))?.into()));
            for j in 0..8 {
                inp.push((Cow::Borrowed(names_k[j].as_str()), TensorRef::from_array_view((vec![1, i, H, HD], &kbuf[j][..i * H * HD]))?.into()));
                inp.push((Cow::Borrowed(names_v[j].as_str()), TensorRef::from_array_view((vec![1, i, H, HD], &vbuf[j][..i * H * HD]))?.into()));
            }
            let out = self.dec.run(inp)?;
            let (_, lg) = out["logits"].try_extract_tensor::<f32>()?;
            let (_, nk) = out["new_k"].try_extract_tensor::<f32>()?;
            let (_, nv) = out["new_v"].try_extract_tensor::<f32>()?;
            for j in 0..8 {
                kbuf[j][i * H * HD..(i + 1) * H * HD].copy_from_slice(&nk[j * H * HD..(j + 1) * H * HD]);
                vbuf[j][i * H * HD..(i + 1) * H * HD].copy_from_slice(&nv[j * H * HD..(j + 1) * H * HD]);
            }
            let lg = lg.to_vec();
            drop(out);
            let row = if i < prefix.len() { prefix[i] } else { self.constrain(&lg, anchor) };
            rows.push(row);
            self.steps += 1;
        }
        self.dec_s += t0.elapsed().as_secs_f64();
        Ok(rows)
    }
}

fn clone_ref<'a>(v: &'a SessionInputValue<'_>) -> SessionInputValue<'a> {
    SessionInputValue::View((**v).view())
}

/// premier indice du maximum (torch.argmax / np.argmax)
pub fn argmax(v: &[f32]) -> usize {
    let mut b = 0;
    for i in 1..v.len() {
        if v[i] > v[b] {
            b = i;
        }
    }
    b
}
