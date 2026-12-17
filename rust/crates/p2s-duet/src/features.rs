//! Fenêtres d'entrée de DuET comme `duet.features.build_window` / `RollRenderer` (50 i/s,
//! 88 hauteurs, maintien, son avec pédale, attaques, vélocité d'attaque, pédale, disponibilité).

use crate::midi::Perf;

pub const FPS: f64 = 50.0;
pub const NP: usize = 88;
pub const PMIN: i64 = 21;
pub const NFEAT: usize = 4 * NP + 2;

pub struct Window {
    pub left: f64,
    pub nf: usize,
    pub roll: Vec<f32>, // [354, nf]
    pub frame_times_rel: Vec<f32>,
    pub frame_valid: Vec<bool>,
    pub frame_is_context: Vec<bool>,
    pub ids: Vec<usize>,
    pub note_pitch: Vec<i64>,
    pub note_onset_rel: Vec<f32>,
    pub note_duration_sec: Vec<f32>,
    pub note_velocity: Vec<f32>,
    pub note_is_context: Vec<bool>,
}

/// np.searchsorted(a, v, side) sur un tableau trié
fn ss_left(a: &[f64], v: f64) -> usize {
    a.partition_point(|&x| x < v)
}
fn ss_right(a: &[f64], v: f64) -> usize {
    a.partition_point(|&x| x <= v)
}

fn pymax(a: f64, b: f64) -> f64 {
    if b > a { b } else { a }
}
fn pymin(a: f64, b: f64) -> f64 {
    if b < a { b } else { a }
}

fn argsort_stable(v: &[f64], idx: &mut Vec<usize>) {
    idx.sort_by(|&a, &b| v[a].partial_cmp(&v[b]).unwrap());
}

/// RollRenderer._sounding_offsets
pub fn sounding_offsets(pitch: &[i64], onset: &[f64], offset: &[f64], pt: &[f64], pv: &[i8], end_time: f64) -> Vec<f64> {
    let mut release = offset.to_vec();
    if pt.is_empty() {
        return release;
    }
    let up: Vec<f64> = pt.iter().zip(pv).filter(|(_, &v)| v == 0).map(|(&t, _)| t).collect();
    for i in 0..offset.len() {
        let st = ss_right(pt, offset[i]) as i64 - 1;
        let down = st >= 0 && pv[st.max(0) as usize] > 0;
        if down {
            let nu = ss_right(&up, offset[i]);
            release[i] = pymax(offset[i], if nu < up.len() { up[nu] } else { end_time });
        }
    }
    let mut ps: Vec<i64> = pitch.to_vec();
    ps.sort();
    ps.dedup();
    for p in ps {
        let mut slots: Vec<usize> = (0..pitch.len()).filter(|&i| pitch[i] == p).collect();
        argsort_stable(onset, &mut slots);
        for w in slots.windows(2) {
            let (i, n) = (w[0], w[1]);
            release[i] = pymax(offset[i], pymin(release[i], onset[n]));
        }
    }
    release
}

/// RollRenderer._render_roll -> [354, F] (rangé par canal)
fn render_roll(ft: &[f64], pitch: &[i64], onset: &[f64], offset: &[f64], pt: &[f64], pv: &[i8], vel: &[i64]) -> Vec<f32> {
    let nf = ft.len();
    let mut roll = vec![0f32; NFEAT * nf];
    let step = if nf > 1 { ft[1] - ft[0] } else { 1.0 / FPS };
    let release = sounding_offsets(pitch, onset, offset, pt, pv, ft[nf - 1] + step);
    let mx = ft.iter().fold(0f64, |a, &x| pymax(a, x.abs()));
    let tol = 8.0 * f64::EPSILON * pymax(1.0, mx);
    let st: Vec<f64> = ft.iter().map(|&t| t + tol).collect();
    let (held, sus, ons, vo) = (0, NP, 2 * NP, 3 * NP);
    for i in 0..pitch.len() {
        let row = pitch[i] - PMIN;
        if !(0..NP as i64).contains(&row) {
            continue;
        }
        let row = row as usize;
        let j0 = ss_left(&st, onset[i]);
        let j1 = ss_left(&st, offset[i]);
        let j2 = ss_left(&st, release[i]);
        let ev = ((onset[i] - ft[0]) / step).round_ties_even() as i64;
        for j in j0..j1.max(j0) {
            roll[(held + row) * nf + j] = 1.0;
        }
        for j in j0..j2.max(j0) {
            roll[(sus + row) * nf + j] = 1.0;
        }
        if onset[i] >= ft[0] && ev >= 0 && (ev as usize) < nf {
            let e = ev as usize;
            roll[(ons + row) * nf + e] = 1.0;
            let cur = roll[(vo + row) * nf + e] as f64;
            roll[(vo + row) * nf + e] = pymax(cur, vel[i] as f64 / 127.0) as f32;
        }
    }
    let has_pedal = !pt.is_empty();
    for j in 0..nf {
        let p = if has_pedal {
            let idx = ss_right(pt, ft[j]) as i64 - 1;
            if idx >= 0 { pv[idx as usize] as f32 } else { 0.0 }
        } else {
            0.0
        };
        roll[(4 * NP) * nf + j] = p;
        roll[(4 * NP + 1) * nf + j] = if has_pedal { 1.0 } else { 0.0 };
    }
    roll
}

/// build_window(data, start) : son entrant rendu, jetons dans [start-8, start+32)
pub fn build_window(d: &Perf, start: f64) -> Window {
    let left = pymax(0.0, start - 8.0);
    let end = start + 32.0;
    let nf = ((end - left) * FPS).round_ties_even() as usize;
    let rel: Vec<f64> = (0..nf).map(|i| i as f64 / FPS).collect();
    let times: Vec<f64> = rel.iter().map(|&r| left + r).collect();
    let valid: Vec<bool> = times.iter().map(|&t| t >= 0.0 && t < d.duration_sec).collect();
    let mut po: Vec<usize> = (0..d.pedal_time.len()).collect();
    argsort_stable(&d.pedal_time, &mut po);
    let pt: Vec<f64> = po.iter().map(|&i| d.pedal_time[i]).collect();
    let pv: Vec<i8> = po.iter().map(|&i| d.pedal_value[i]).collect();
    let sounding = sounding_offsets(&d.pitch, &d.onset, &d.offset, &pt, &pv, end);
    let n = d.pitch.len();
    let keep: Vec<bool> = (0..n).map(|i| d.onset[i] < end && sounding[i] > left && (0..=127).contains(&d.pitch[i])).collect();
    let kk: Vec<usize> = (0..n).filter(|&i| keep[i]).collect();
    let g = |v: &[f64]| kk.iter().map(|&i| v[i]).collect::<Vec<f64>>();
    let mut roll = render_roll(
        &times,
        &kk.iter().map(|&i| d.pitch[i]).collect::<Vec<_>>(),
        &g(&d.onset),
        &g(&d.offset),
        &pt,
        &pv,
        &kk.iter().map(|&i| d.vel[i]).collect::<Vec<_>>(),
    );
    for c in 0..NFEAT {
        for j in 0..nf {
            if !valid[j] {
                roll[c * nf + j] = 0.0;
            }
        }
    }
    let mut ids: Vec<usize> = (0..n).filter(|&i| keep[i] && d.onset[i] >= left).collect();
    argsort_stable(&d.onset, &mut ids);
    let frame_is_context = (0..nf).map(|j| !(rel[j] >= start - left && rel[j] < end - left && valid[j])).collect();
    Window {
        left,
        nf,
        roll,
        frame_times_rel: rel.iter().map(|&r| r as f32).collect(),
        frame_valid: valid,
        frame_is_context,
        note_pitch: ids.iter().map(|&i| d.pitch[i]).collect(),
        note_onset_rel: ids.iter().map(|&i| (d.onset[i] - left) as f32).collect(),
        note_duration_sec: ids.iter().map(|&i| (d.offset[i] - d.onset[i]) as f32).collect(),
        note_velocity: ids.iter().map(|&i| d.vel[i] as f32 / 127.0f32).collect(),
        note_is_context: ids.iter().map(|&i| !(d.onset[i] >= start && d.onset[i] < end)).collect(),
        ids,
    }
}
