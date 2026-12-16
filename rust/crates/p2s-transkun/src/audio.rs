//! Lecture audio : symphonia (WAV, FLAC, OGG/Vorbis, MP3, AAC…) ; si la fréquence n'est pas
//! celle attendue, ou si symphonia échoue, repli sur ffmpeg en sous-processus (s16le, `fs` Hz).

use anyhow::{bail, Context, Result};
use std::path::Path;
use std::process::Command;

/// Audio décodé : un vecteur d'échantillons f32 par canal.
pub struct Audio {
    pub fs: u32,
    pub channels: Vec<Vec<f32>>,
}

/// Décode `path` à `fs` Hz (canaux conservés, comme `transcribe.read_wav` côté Python).
pub fn load(path: &Path, fs: u32) -> Result<Audio> {
    match decode_symphonia(path) {
        Ok(a) if a.fs == fs => Ok(a),
        _ => decode_ffmpeg(path, fs),
    }
}

fn decode_symphonia(path: &Path) -> Result<Audio> {
    use symphonia::core::audio::SampleBuffer;
    use symphonia::core::codecs::DecoderOptions;
    use symphonia::core::formats::FormatOptions;
    use symphonia::core::io::MediaSourceStream;
    use symphonia::core::meta::MetadataOptions;
    use symphonia::core::probe::Hint;

    let file = std::fs::File::open(path)?;
    let mss = MediaSourceStream::new(Box::new(file), Default::default());
    let mut hint = Hint::new();
    if let Some(ext) = path.extension().and_then(|e| e.to_str()) {
        hint.with_extension(ext);
    }
    let probed = symphonia::default::get_probe().format(
        &hint, mss, &FormatOptions::default(), &MetadataOptions::default())?;
    let mut format = probed.format;
    let track = format.default_track().context("pas de piste audio")?;
    let track_id = track.id;
    let fs = track.codec_params.sample_rate.context("fréquence inconnue")?;
    let nch = track.codec_params.channels.context("canaux inconnus")?.count();
    let mut dec = symphonia::default::get_codecs().make(&track.codec_params, &DecoderOptions::default())?;
    let mut inter: Vec<f32> = Vec::new();
    loop {
        let packet = match format.next_packet() {
            Ok(p) => p,
            Err(symphonia::core::errors::Error::IoError(e))
                if e.kind() == std::io::ErrorKind::UnexpectedEof => break,
            Err(e) => return Err(e.into()),
        };
        if packet.track_id() != track_id {
            continue;
        }
        let buf = dec.decode(&packet)?;
        let mut sb = SampleBuffer::<f32>::new(buf.capacity() as u64, *buf.spec());
        sb.copy_interleaved_ref(buf);
        inter.extend_from_slice(sb.samples());
    }
    Ok(deinterleave(&inter, nch, fs))
}

fn deinterleave(inter: &[f32], nch: usize, fs: u32) -> Audio {
    let n = inter.len() / nch;
    let mut channels = vec![Vec::with_capacity(n); nch];
    for (i, s) in inter.iter().enumerate().take(n * nch) {
        channels[i % nch].push(*s);
    }
    Audio { fs, channels }
}

fn decode_ffmpeg(path: &Path, fs: u32) -> Result<Audio> {
    let out = Command::new("ffmpeg")
        .args(["-v", "error", "-nostdin", "-i"])
        .arg(path)
        .args(["-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1", "-ar", &fs.to_string(), "-"])
        .output()
        .context("ffmpeg introuvable")?;
    if !out.status.success() {
        bail!("ffmpeg : {}", String::from_utf8_lossy(&out.stderr));
    }
    let x: Vec<f32> = out.stdout.chunks_exact(2)
        .map(|b| i16::from_le_bytes([b[0], b[1]]) as f32 / 32768.0).collect();
    Ok(Audio { fs, channels: vec![x] })
}
