//! Écriture MIDI comme `transkun.Data.writeMidi` + pretty_midi (960 ticks/noire, 120 bpm,
//! piano acoustique, pédales -64/-67 en contrôleurs 64/67).

use crate::Note;
use anyhow::Result;
use midly::{num::*, Format, Header, MetaMessage, MidiMessage, Smf, Timing, TrackEvent, TrackEventKind};
use std::path::Path;

const TPQ: u16 = 960;
const TICKS_PER_S: f64 = TPQ as f64 * 2.0; // 120 bpm

pub fn write(notes: &[Note], path: &Path) -> Result<()> {
    // (tick, priorité, message) ; priorité : contrôleurs < note_off < note_on (comme pretty_midi)
    let mut ev: Vec<(u64, u8, MidiMessage)> = Vec::new();
    let tick = |t: f64| (t * TICKS_PER_S).round().max(0.0) as u64;
    for n in notes {
        if n.pitch > 0 {
            let k = u7::new(n.pitch as u8);
            ev.push((tick(n.start), 2, MidiMessage::NoteOn { key: k, vel: u7::new(n.velocity) }));
            ev.push((tick(n.end), 1, MidiMessage::NoteOff { key: k, vel: u7::new(0) }));
        } else {
            let c = u7::new((-n.pitch) as u8);
            ev.push((tick(n.start), 0, MidiMessage::Controller { controller: c, value: u7::new(n.velocity) }));
            ev.push((tick(n.end), 0, MidiMessage::Controller { controller: c, value: u7::new(0) }));
        }
    }
    ev.sort_by_key(|e| (e.0, e.1));
    let meta = vec![
        TrackEvent { delta: u28::new(0), kind: TrackEventKind::Meta(MetaMessage::Tempo(u24::new(500_000))) },
        TrackEvent { delta: u28::new(0), kind: TrackEventKind::Meta(MetaMessage::EndOfTrack) },
    ];
    let mut tr = vec![TrackEvent {
        delta: u28::new(0),
        kind: TrackEventKind::Midi { channel: u4::new(0), message: MidiMessage::ProgramChange { program: u7::new(0) } },
    }];
    let mut last = 0u64;
    for (t, _, m) in ev {
        tr.push(TrackEvent { delta: u28::new((t - last) as u32), kind: TrackEventKind::Midi { channel: u4::new(0), message: m } });
        last = t;
    }
    tr.push(TrackEvent { delta: u28::new(0), kind: TrackEventKind::Meta(MetaMessage::EndOfTrack) });
    let smf = Smf { header: Header::new(Format::Parallel, Timing::Metrical(u15::new(TPQ))), tracks: vec![meta, tr] };
    smf.save(path)?;
    Ok(())
}
