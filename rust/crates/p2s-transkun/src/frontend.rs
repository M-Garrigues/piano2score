//! Frontal de Transkun 2.0 (MelSpectrum de transkun/Util.py), reproduit à l'identique :
//! trames de 4096 avec rembourrage d'une demi-trame, normalisation de gain sur le segment
//! (moyenne, écart type non biaisé), 6 fenêtres (Hann + 5 gaussiennes apprises), rFFT
//! « ortho », puissance moyennée sur les canaux, banc mel 229, log normalisé.

use anyhow::{Context, Result};
use realfft::RealFftPlanner;
use serde::Deserialize;
use std::path::Path;

#[derive(Deserialize, Clone)]
pub struct FrontendConf {
    pub hop: usize,
    pub win: usize,
    pub fs: u32,
    pub eps: f64,
    pub n_windows: usize,
    pub n_freq: usize,
    pub n_mels: usize,
    pub pitches: Vec<i32>,
    pub segment_s: f64,
    pub hop_s: f64,
}

pub struct Frontend {
    pub conf: FrontendConf,
    windows: Vec<f32>, // [n_windows, win]
    mel: Vec<f32>,     // [n_freq, n_mels]
    mel_range: Vec<(usize, usize)>, // bandes non nulles de chaque filtre mel
}

fn read_f32(path: &Path) -> Result<Vec<f32>> {
    let b = std::fs::read(path).with_context(|| format!("lecture {}", path.display()))?;
    Ok(b.chunks_exact(4).map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]])).collect())
}

impl Frontend {
    pub fn load(dir: &Path) -> Result<Self> {
        let conf: FrontendConf =
            serde_json::from_str(&std::fs::read_to_string(dir.join("transkun_frontend.json"))?)?;
        let windows = read_f32(&dir.join("transkun_windows.f32"))?;
        let mel = read_f32(&dir.join("transkun_mel.f32"))?;
        anyhow::ensure!(windows.len() == conf.n_windows * conf.win);
        anyhow::ensure!(mel.len() == conf.n_freq * conf.n_mels);
        let (nf, nm) = (conf.n_freq, conf.n_mels);
        let mel_range = (0..nm).map(|m| {
            let nz: Vec<usize> = (0..nf).filter(|&b| mel[b * nm + m] != 0.0).collect();
            if nz.is_empty() { (0, 0) } else { (nz[0], nz[nz.len() - 1] + 1) }
        }).collect();
        Ok(Self { conf, windows, mel, mel_range })
    }

    pub fn n_frames(&self, seg_len: usize) -> usize {
        seg_len.div_ceil(self.conf.hop) + 1
    }

    /// seg : un segment par canal (même longueur). Sortie [T, n_mels, n_windows] aplatie.
    pub fn features(&self, seg: &[Vec<f32>]) -> Vec<f32> {
        let c = &self.conf;
        let (hop, win, nw, nf, nm) = (c.hop, c.win, c.n_windows, c.n_freq, c.n_mels);
        let n = seg[0].len();
        let t = self.n_frames(n);
        let lpad = win / 2;
        // statistiques de gain sur toutes les trames (échantillons recouvrants), en f64
        let sample = |ch: &Vec<f32>, k: isize| -> f32 {
            if k < 0 || k as usize >= n { 0.0 } else { ch[k as usize] }
        };
        let (mut s1, mut cnt) = (0f64, 0f64);
        for ch in seg {
            for f in 0..t {
                let o = (f * hop) as isize - lpad as isize;
                for k in 0..win {
                    s1 += sample(ch, o + k as isize) as f64;
                }
                cnt += win as f64;
            }
        }
        let mean = s1 / cnt;
        let mut s2 = 0f64;
        for ch in seg {
            for f in 0..t {
                let o = (f * hop) as isize - lpad as isize;
                for k in 0..win {
                    let d = sample(ch, o + k as isize) as f64 - mean;
                    s2 += d * d;
                }
            }
        }
        let std = (s2 / (cnt - 1.0)).sqrt();
        let (meanf, scale) = (mean as f32, (std + 1e-8) as f32);

        let feats: Vec<Vec<f32>> = {
            use rayon::prelude::*;
            (0..t).into_par_iter().map(|f| {
                let mut planner = RealFftPlanner::<f32>::new();
                let fft = planner.plan_fft_forward(win);
                let mut inbuf = fft.make_input_vec();
                let mut spec = fft.make_output_vec();
                let norm = 1.0 / (win as f32).sqrt();
                let mut power = vec![0f32; nw * nf];
                let o = (f * hop) as isize - lpad as isize;
                for ch in seg {
                    let frame: Vec<f32> = (0..win)
                        .map(|k| (sample(ch, o + k as isize) - meanf) / scale).collect();
                    for w in 0..nw {
                        let wv = &self.windows[w * win..(w + 1) * win];
                        for k in 0..win {
                            inbuf[k] = frame[k] * wv[k];
                        }
                        fft.process(&mut inbuf, &mut spec).unwrap();
                        for (b, z) in spec.iter().enumerate() {
                            let (re, im) = (z.re * norm, z.im * norm);
                            power[w * nf + b] += re * re + im * im;
                        }
                    }
                }
                let inv = 1.0 / seg.len() as f32;
                let eps = c.eps as f32;
                let (leps, deno) = ((c.eps).ln() as f32, -(c.eps).ln() as f32);
                let mut out = vec![0f32; nm * nw];
                for w in 0..nw {
                    let p = &power[w * nf..(w + 1) * nf];
                    for m in 0..nm {
                        let mut acc = 0f32;
                        let (lo, hi) = self.mel_range[m];
                        for b in lo..hi {
                            acc += p[b] * inv * self.mel[b * nm + m];
                        }
                        out[m * nw + w] = ((acc + eps).ln() - leps) / deno;
                    }
                }
                out
            }).collect()
        };
        feats.concat()
    }
}
