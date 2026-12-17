//! Parité des jetons avec DuET PyTorch sur 3 extraits du banc B (B02 Bach, B07 Chopin,
//! B11 Schubert). Références : `bench/phase3_duet_parity.py run torch data/phase3/torch_r1`.
//! Ignoré (avec message) si les modèles, la référence ou ORT_DYLIB_PATH manquent.
//!   ORT_DYLIB_PATH=... cargo test --release -p p2s-duet -- --nocapture
use std::path::PathBuf;

#[test]
fn tokens_identiques_a_pytorch() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../..");
    let models = root.join("data/models/onnx");
    let refd = root.join("data/phase3/torch_r1");
    if std::env::var("ORT_DYLIB_PATH").is_err() || !models.join("duet_encoder.onnx").exists() || !refd.exists() {
        eprintln!("test ignoré : ORT_DYLIB_PATH, data/models/onnx/duet_*.onnx ou {} absents", refd.display());
        return;
    }
    let env = p2s_duet::init_ort().unwrap();
    let mut m = p2s_duet::model::Model::load(&env, &models, 4, 2).unwrap();
    for (name, dir) in [("B02", "B02_Bach_Fugue_bwv_858"), ("B07", "B07_Chopin_Polonaises_53"),
                        ("B11", "B11_Schubert_Impromptu_op.90_D.899_4_no_repeat")] {
        let d = p2s_duet::midi::read(&root.join("data/bench/B").join(dir).join("ref_perf.mid")).unwrap();
        let mut cache = Default::default();
        let recs = p2s_duet::transcribe(&mut m, &d, &mut cache).unwrap();
        let got = serde_json::to_value(&recs).unwrap();
        let want: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(refd.join(name).join("notes.json")).unwrap()).unwrap();
        assert_eq!(got, want, "{name} : jetons différents");
        eprintln!("{name} : {} notes, jetons identiques", recs.len());
    }
}
