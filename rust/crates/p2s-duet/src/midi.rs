//! Lecture du MIDI de jeu comme `duet.midi.read_performance_midi` (mido) : appariement FIFO,
//! notes de durée non positive ignorées, pédale 64 combinée par OU sur les canaux.

use anyhow::{bail, Result};
use midly::{MetaMessage, MidiMessage, Smf, Timing, TrackEventKind};
use std::collections::{BTreeMap, HashMap, VecDeque};
use std::path::Path;

pub struct Perf {
    pub pitch: Vec<i64>,
    pub onset: Vec<f64>,
    pub offset: Vec<f64>,
    pub vel: Vec<i64>,
    pub pedal_time: Vec<f64>,
    pub pedal_value: Vec<i8>,
    pub duration_sec: f64,
}

pub fn read(path: &Path) -> Result<Perf> {
    let bytes = std::fs::read(path)?;
    let smf = Smf::parse(&bytes)?;
    let tpb = match smf.header.timing {
        Timing::Metrical(t) if t.as_int() > 0 => t.as_int() as f64,
        _ => bail!("Only synchronous type 0/1 MIDI with positive PPQ is supported"),
    };
    if matches!(smf.header.format, midly::Format::Sequential) {
        bail!("Only synchronous type 0/1 MIDI with positive PPQ is supported");
    }
    // (tick, piste, ordre, événement) triés comme Python
    let mut ev = Vec::new();
    for (tid, track) in smf.tracks.iter().enumerate() {
        let mut tick: u64 = 0;
        for (order, e) in track.iter().enumerate() {
            tick += e.delta.as_int() as u64;
            ev.push((tick, tid, order, e.kind));
        }
    }
    ev.sort_by_key(|x| (x.0, x.1, x.2));
    let mut active: HashMap<(usize, u8, u8), VecDeque<usize>> = HashMap::new();
    let mut notes: Vec<(i64, f64, Option<f64>, i64)> = Vec::new();
    let (mut pedal_time, mut pedal_value) = (Vec::new(), Vec::new());
    let mut pedal_state: BTreeMap<u8, bool> = BTreeMap::new();
    let (mut tempo, mut prev, mut seconds) = (500000u32, 0u64, 0.0f64);
    let mut tempo_at: HashMap<u64, u32> = HashMap::new();
    for (tick, tid, _, kind) in ev {
        let scale = tempo as f64 * 1e-6 / tpb;
        seconds += (tick - prev) as f64 * scale;
        prev = tick;
        match kind {
            TrackEventKind::Meta(MetaMessage::Tempo(t)) => {
                let t = t.as_int();
                if let Some(&o) = tempo_at.get(&tick) {
                    if o != t {
                        bail!("Conflicting MIDI tempos at tick {tick}");
                    }
                }
                if t == 0 {
                    bail!("MIDI tempo must be positive");
                }
                tempo_at.insert(tick, t);
                tempo = t;
            }
            TrackEventKind::Midi { channel, message } => {
                let ch = channel.as_int();
                match message {
                    MidiMessage::NoteOn { key, vel } if vel.as_int() > 0 => {
                        let id = notes.len();
                        notes.push((key.as_int() as i64, seconds, None, vel.as_int() as i64));
                        active.entry((tid, ch, key.as_int())).or_default().push_back(id);
                    }
                    MidiMessage::NoteOn { key, .. } | MidiMessage::NoteOff { key, .. } => {
                        let q = active.entry((tid, ch, key.as_int())).or_default();
                        let Some(id) = q.pop_front() else { continue };
                        if seconds <= notes[id].1 {
                            continue;
                        }
                        notes[id].2 = Some(seconds);
                    }
                    MidiMessage::Controller { controller, value } if controller.as_int() == 64 => {
                        pedal_state.insert(ch, value.as_int() >= 64);
                        pedal_time.push(seconds);
                        pedal_value.push(pedal_state.values().any(|&v| v) as i8);
                    }
                    MidiMessage::Controller { controller, .. } if matches!(controller.as_int(), 120 | 123) => {
                        if active.iter().any(|(k, q)| k.1 == ch && !q.is_empty()) {
                            bail!("All-notes-off/all-sound-off with active notes is ambiguous");
                        }
                    }
                    _ => {}
                }
            }
            _ => {}
        }
    }
    let notes: Vec<_> = notes.into_iter().filter(|n| n.2.is_some()).collect();
    if notes.is_empty() {
        bail!("MIDI contains no valid notes");
    }
    let mut p = Perf { pitch: vec![], onset: vec![], offset: vec![], vel: vec![], pedal_time, pedal_value, duration_sec: 0.0 };
    for (k, on, off, v) in notes {
        p.pitch.push(k);
        p.onset.push(on);
        p.offset.push(off.unwrap());
        p.vel.push(v);
    }
    let mo = p.offset.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let mp = p.pedal_time.iter().cloned().fold(0.0, f64::max);
    p.duration_sec = if mp > mo { mp } else { mo };
    Ok(p)
}
