//! Décodage semi-CRF d'intervalles (viterbiBackward de transkun/CRF/NeuralSemiCRFInterval.py).
//! Score de bruit nul (le modèle 2.0 n'en a pas). Une piste par hauteur, indépendantes.

/// Tables de retour arrière d'une piste. `s` : matrice [Te, Tb] (fin, début), ligne-majeure.
pub struct Tables {
    /// ptr[b] : -1 = saut ; sinon fin = b + 1 + ptr[b]
    pub ptr: Vec<i32>,
    pub diag_pos: Vec<bool>,
}

pub fn viterbi(s: &[f32], t: usize) -> Tables {
    // transposée locale [Tb, Te] pour un accès contigu par début
    let mut st = vec![0f32; t * t];
    for e in 0..t {
        for b in 0..t {
            st[b * t + e] = s[e * t + b];
        }
    }
    let diag: Vec<f32> = (0..t).map(|i| s[i * t + i]).collect();
    let mut q = vec![0f32; t];
    let mut ptr = vec![-1i32; t.saturating_sub(1)];
    q[t - 1] = if diag[t - 1] > 0.0 { diag[t - 1] } else { 0.0 };
    for b in (0..t - 1).rev() {
        let row = &st[b * t..(b + 1) * t];
        let mut best = q[b + 1]; // saut
        let mut sel: i32 = 0;
        for e in (b + 1)..t {
            let v = q[e] + row[e];
            if v > best {
                best = v;
                sel = (e - b) as i32;
            }
        }
        ptr[b] = sel - 1;
        q[b] = best + if diag[b] > 0.0 { diag[b] } else { 0.0 };
    }
    Tables { ptr, diag_pos: diag.iter().map(|&d| d > 0.0).collect() }
}

pub fn backtrack(tb: &Tables, forced: usize) -> Vec<(usize, usize)> {
    let t = tb.diag_pos.len();
    let mut res = Vec::new();
    let mut j = forced;
    while j + 1 < t {
        let s = tb.ptr[j];
        if tb.diag_pos[j] {
            res.push((j, j));
        }
        if s < 0 {
            j += 1;
        } else {
            let i = s as usize + j + 1;
            res.push((j, i));
            j = i;
        }
    }
    if tb.diag_pos[t - 1] {
        res.push((t - 1, t - 1));
    }
    res
}
