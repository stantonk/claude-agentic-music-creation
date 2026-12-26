# Change log

What changed for people who use this, newest first.

## 2026-12-26: Hear chords, measure one part, and lessons from producing a song

Nothing to install or restart, if you already have the listening tools.

### Changed

- `examples/` is now `transcribe/`. Run its scripts as `python3 -m transcribe.voice memo.wav`

### Added

- `listen` also prints a song's key, the chord in each bar, each chord's place in the key, and
  the bass note under it
- `measure/` compares one part of a finished song with ours: where the width comes from, how
  bright the synths are, what the bass does against the kick, and the notes of the sung tune.
  See "Measuring one part of a song" in `AGENTS.md`
- "Making a song better" in `AGENTS.md`: the loop of play, record, measure your song against the
  lessons in `docs/`, change and measure again
- Lessons in `docs/song-structure.md`: ending a song, a verse with its own tune, the section
  before a chorus, and snare rolls
- Lessons in `docs/mixing.md`: a bass that stays out of the kick's way, and where a wide chorus
  gets its width

## 2026-12-25: Learn from a finished song, and the rush before a drop

Restart the engine to get `riser`, and run `scripts/install.sh --listen` to get the listening tools.

### Added

- `riser`, the rush of air before a drop: one long note of soft noise that comes out of
  nothing, gets brighter and rushes in. `pF "clearlows"` cuts its rumble away at the very end,
  so the drop's bass lands in empty space. See "A big trance synth" in `README.md`

- Learn from a finished song. `uv run python -m agentic_music.listen song.m4a` finds its tempo
  and sections, splits it into drums, bass line, voice and the rest, and shows what changes
  in the bars before each drop
- `scripts/install.sh --listen` installs the tools this needs. It is optional, and about 900 MB

## 2026-12-25: Finish a whole mix

Restart the engine to get this. No need to run the installer again.

### Added

- Finish a whole mix with `pF "finish"` on `d1`. It makes a song fuller and louder without
  crackling. Songs that don't use it sound the same as before
- The mixing guide has a section on dance music, including how to make synths sound wide

## 2026-12-25: Controls without a song, and full sound in AirPods

Restart the engine, and open the player again, to get this. No need to run the installer.

### Added

- The player opens without a song too, with `python3 -m agentic_music.play`. Its keys then
  pause, resume and move through whatever is playing. Claude can still open a song in it

### Fixed

- Dictating no longer spoils the sound in AirPods and other Bluetooth headphones. While the
  engine is on, it keeps the Mac on its own microphone instead of the headphones', and
  tells you when it changes it
- If the headphones' microphone is used anyway, the engine starts its sound again afterwards
- When the engine restarts, the player waits and then plays on from the same spot

## 2026-12-25: A trance synth

Restart the engine to get this. No need to run the installer again.

### Added

- A big, wide synth, `trancesaw`, for soaring leads and chords. It is modelled on
  measurements of the Roland JP-8000, and can dip on every beat to make way for the kick

## 2026-12-24: A guide to mixing

No need to run the installer again or restart the engine.

### Added

- A [guide to mixing](docs/mixing.md), so Claude can balance a band: clearing room for each
  part, where to stand the players, and settings to start from

## 2026-12-24: Room for the bass

Restart the engine to get this. No need to run the installer again.

### Added

- Two more boxes for the guitar chain, after the amp: `lowcut` leaves room for the bass, and
  `place` stands the amp to the left or right. Songs that don't use them sound the same

## 2026-12-24: A guide to guitar solos

No need to run the installer again or restart the engine.

### Added

- A [guide to guitar solos](docs/guitar-solos.md), so Claude plays with more feel: louder and
  softer notes, bends, slides, hammer-ons, and quick notes that fit the groove

## 2026-12-24: The music pauses while you dictate

Close the player and open it again to get this. No need to restart the engine.

### Added

- The player pauses while you are dictating, or while any app is using your microphone,
  then plays on from the same spot

## 2026-12-24: A player you and Claude share

No need to run the installer again or restart the engine.

### Added

- A player for whole songs, with the time, pause and rewind:
  `python3 -m agentic_music.play solos/belief.tidal`. Claude can control it too, so
  you can say "pause" or "go back a bit", or stop on a wrong note and say "that one".
  Ask for another song and it opens in the same player

### Fixed

- The player stays open while you restart the engine, and says when the engine is off

## 2026-12-23: Grand piano, and a startup fix

Restart the engine to get this.

### Added

- `grandpiano`, a real grand piano. `grandpianoloud`, `grandpianosoft` and `grandpianosoftest`
  are the same piano hit harder or softer

### Fixed

- The engine sometimes froze while starting, then said "The pattern took too long (over 60s)."

## 2026-12-23: Better Wind Cries Mary demo

### Changed

- "The Wind Cries Mary" demo has the right rhythm in its opening chords, and the muted "chk"
  between them. It needs the `deadstrings` sound from the update below

## 2026-12-23: Muted strings

Restart the engine to get this.

### Added

- `deadstrings`: a strum across muted strings, for the percussive "chk" between chords. Send
  it through the same pedals and amp as the guitar, which make it fat

### Fixed

- The `bend` example in the README, which made no sound. The list of times needs `pure` in
  front of it: `pS "bend" (pure "0 0 0.1 2")`

## 2026-12-23: Real guitars, pedals and amps

Run `scripts/install.sh` again to get the new instruments, then restart the engine. They need
about 6 GB of space.

### Added

- Recordings of real instruments: drums, guitars, basses, saxophones, pianos, an orchestra
  and more. The electric guitars, bass guitar and rock drums have names ready to use, such as
  `greenguitar`, `growlybass` and `rustykick`
- Guitar and bass notes that bend, slide and hammer on as one ringing string (`bend`), with
  vibrato that only pushes the pitch up, as a finger does (`vibrato`)
- A Tube Screamer and a Klon Centaur, worked out from the parts in their circuits
- Two guitar amps: a cranked Marshall and a Tone King Imperial
- A Stratocaster neck pickup sound, and compression for drum kits
- `solos/`, with two short demos: "Belief" and "The Wind Cries Mary"
- This change log

## 2026-12-23: First release

### Added

- An engine that plays Tidal patterns from the terminal, and changes them without stopping
  the music
- `send`, which plays a pattern or says what is wrong with it
- `record`, which saves what is playing to a WAV file
- An installer for SuperCollider, SuperDirt, Tidal, synths and drum machines
- Example scripts that find the notes in whistling, singing and guitar recordings
- Instructions for coding agents on making music with someone
