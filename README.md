# agentic-music

Make music by talking to [Claude Code](https://claude.com/claude-code). Describe what you
want, or record yourself singing or playing it. Claude turns it into music, and you hear
each change live, without the song stopping.

Under the hood, Claude writes short patterns in [Tidal](https://tidalcycles.org), a
language for making music with code, and SuperCollider turns them into sound. Both run in
the background. You can also write the patterns yourself.

## Install

You'll need:

- A Mac. We've only tried this on one, with Apple silicon, so please report any trouble
- [Claude Code](https://claude.com/claude-code)
- [Homebrew](https://brew.sh)
- Apple's command line tools, which include Python: `xcode-select --install`
- About 10 GB of free space

Then, in this folder:

    scripts/install.sh

It installs everything else: SuperCollider, Tidal, the synths and the samples. It is
safe to run again, and `scripts/install.sh --check` shows what is missing.

To take recordings of whole songs apart as well, run `scripts/install.sh --listen`. It is
optional, needs [uv](https://docs.astral.sh/uv/), and adds about 900 MB of Python libraries
in `.venv`, including [Demucs](https://github.com/facebookresearch/demucs), which splits a
song into drums, bass, voice and the rest. Everything runs on your own computer. Run things
that use them with `uv run python`.

The drum samples come from [tidal-drum-machines](https://github.com/geikha/tidal-drum-machines),
which doesn't state a license. Keep that in mind if you plan to release music made with them.

The real instruments are free to make music with, and take about 6 GB of space:

| Instrument | Recordings |
|---|---|
| Rock drums | [Big Rusty Drums](https://github.com/sfzinstruments/karoryfer.big-rusty-drums) by Karoryfer Samples |
| Jazz drums | [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) by Versilian Studios and Karoryfer Samples |
| Two electric guitars | [Black And Green Guitars](https://github.com/sfzinstruments/karoryfer.black-and-green-guitars) by Karoryfer Samples |
| Archtop guitar | [Shinyguitar](https://github.com/sfzinstruments/karoryfer.shinyguitar) by Karoryfer Samples |
| Bass guitar | [Growlybass](https://github.com/sfzinstruments/karoryfer.growlybass) by Karoryfer Samples |
| Double bass | [Meatbass](https://github.com/sfzinstruments/karoryfer.meatbass) by Karoryfer Samples |
| Alto saxophone | [Weresax](https://github.com/sfzinstruments/karoryfer.weresax) by Karoryfer Samples |
| Grand piano | [Splendid Grand Piano](https://github.com/sfzinstruments/SplendidGrandPiano) by Akai |
| Rhodes electric piano | [jRhodes3d](https://github.com/sfzinstruments/jlearman.jRhodes3d) by Jeffrey Learman, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) |
| Orchestra | [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) by Versilian Studios |
| Tenor saxophone, harmonica, mallets, kalimba | [VCSL](https://github.com/sgossner/VCSL) by Versilian Studios |

All but the Rhodes are public domain.

## Play

1. Start the engine and leave it running:

       python3 -m agentic_music.engine

2. In another terminal, open Claude Code in this folder:

       claude

3. Tell it what you want to hear:

   > Read the README. The engine is running. Start with a four on the floor groove at 120 bpm.

Claude writes the pattern and sends it to the engine, and you hear it. Then keep talking:
"add a bass line", "less distorted", "bring the drums back". Claude sends each change
while the music plays. Say "stop" for silence. Ctrl-C in the engine's terminal shuts
everything down.

To see where you are in a song, play it from your own terminal:

    python3 -m agentic_music.play solos/belief.tidal

Space pauses and plays, the left and right arrows go back and forward 5 seconds, and q
stops the music and quits. Leave out the song to control whatever is playing. It also
pauses while an app is using your microphone, such as for dictation, then plays on. A song
with a line like this also gets a progress bar and the name of each section, where the
numbers are bars:

    -- bars: 0 intro, 8 verse, 24 chorus, 40 end

Claude can control the same player. Say "pause", "go back a bit" or "play the chorus", or
pause it yourself and say "that note is off". Claude can see where you stopped, change the
song's file, and play it to you again from there. It can also switch to another song.

## What you can try

You don't need to know Tidal. All of these have worked for us:

**Describe it**

- Build a groove one piece at a time: "four on the floor, 120 bpm", then "the bass is
  too uniform, we need some syncopation"
- Give a chord progression in Roman numerals: "a bass line of the root notes in a
  I – V – vi – IV progression". Chord names work too: "Em D A Bm"
- Start from a feeling: "make some soft piano music", or "Radiohead meets M83, like
  crawling inside a machine and finding a world of wonder"

**Play it or sing it**

Record a voice memo and paste the path to the file. Claude runs or adapts one of the
[example scripts](#find-the-notes-in-a-recording) to find the notes, and you correct it
by ear.

- Sing, hum or whistle a melody, and hear it played on a synth
- Record a guitar solo, and have a synth play it with your timing and bends
- Ask for a click track to play along to. It makes the timing much easier to work out
- Best results: one note at a time, no music in the background, and say what you played
  if you know ("that G is a pull-off")

**React to it**

- Say what you hear, in any words: "too video-game-ey", "it goes sour", "the bass is
  too clean", "a little too national anthem-y"
- Mark the notes you mean: "chords on 1\* 2 3 4\* 5 6 7\*"
- Shape the song: "a pause, then the piano alone, then again with the drums", or "end
  it the same way it starts"
- Ask to hear one spot again, or to undo a change

**Make it together**

- Ask for a harmony to your melody, panned to one side. Ask a sub-agent for another one
  on the other side
- Leave a gap in the song and fill it yourself
- Ask why a chord sounds sad, or what would make it sadder
- Ask Claude to write a song of its own, then tell it what you heard in it

Claude can't hear the music. It works from the notes and numbers, so your ears decide.

## What Claude sends

Claude runs this command for you, and you can run it yourself. Each pattern replaces
what that channel (`d1`, `d2`, ...) was playing, without stopping the music:

    python3 -m agentic_music.send 'd1 $ sound "bd sn"'
    python3 -m agentic_music.send 'd2 $ sound "hh*8" # gain 0.8'
    python3 -m agentic_music.send 'hush'

`send` prints `ok`, or prints the error and exits 1. After an error, the old
pattern keeps playing.

- A `WARNING` after `ok` means the sound has stopped or will be distorted.
- The engine uses the Mac's current sound output. To change it, restart the engine.
- Bluetooth headphones, such as AirPods, distort the music while their microphone is in use.
  So while the engine is on, it keeps the Mac on its own microphone, and says so when it
  changes it. If the headphones' microphone is used anyway, the engine starts its sound again
  afterwards, and the player plays on from the same spot. If your dictation app has its own
  microphone setting, pick the Mac's there too.
- The player can't tell when you are dictating if your dictation app uses a different
  microphone from the one in System Settings > Sound > Input, or if one audio interface is
  both your microphone and your speakers. Press space to pause instead.
- An app that keeps the microphone on, such as a video call, pauses a song as soon as it
  starts. Press space to play on.
- A misspelled sound name is not an error: it is silent, and `.superdirt.log` says so.
- Patterns are Haskell code and can do anything your user can. Only send ones you trust.

## Real guitars, pedals and amps

Some of the real instruments have names ready to use: the guitars `greenguitar` and
`blackguitar` (add `mute` for short, muted notes), the bass `growlybass`, the piano
`grandpiano` (add `loud`, `soft` or `softest` for how hard the keys are hit), and the rock drums,
such as `rustykick`, `rustysnare` and `rustyhat`. The full list is in
[`agentic_music/instruments.scd`](agentic_music/instruments.scd). `deadstrings` is a strum
across muted strings, the percussive "chk" that guitarists play between chords.

A guitar or bass note can bend, slide, hammer on and shake like a string, instead of being
picked again for each new note:

    note "0" # sound "greenguitar" # pS "bend" (pure "0 0 0.1 2") # pF "vibrato" 0.5

- `bend` is pairs of numbers: a time in seconds, and how many half steps away to be by then
- `vibrato` is how far a finger pushes the string, in half steps. It only goes up, because
  pushing a string can only tighten it

Then plug it in. Each knob goes from 0 (off) to 1 unless it says otherwise, and works on
the whole channel. Use any of them together. They are always in this order, except that
`squash` comes first:

| Knob | What it is |
|---|---|
| `pF "neckpickup"` | Makes the guitar sound more like the neck pickup of a Stratocaster |
| `pF "screamer"` | Tube Screamer TS808, worked out from the [parts in its circuit](https://www.electrosmash.com/posts/tube-screamer-analysis/) |
| `pF "klon"` | Klon Centaur, worked out from the [parts in its circuit](https://github.com/jatinchowdhury18/KlonCentaur) |
| `pF "guitaramp"` | A cranked Marshall and its speakers, shaped by ear |
| `pF "imperial"` | A Tone King Imperial that only just breaks up, matched to a recording |
| `pF "ampvolume"` | How loud either amp is |
| `pF "lowcut"` | Takes out the lows after the amp, to leave room for the bass. In Hz: try 100 |
| `pF "place"` | Where the amp stands, from -1 (left) to 1 (right). Use it instead of `pan` with an amp |
| `pF "squash"` | Compression for a drum kit |

[`solos/`](solos) has two short demos of all this. With the engine running:

    python3 -m agentic_music.send "$(cat solos/belief.tidal)"

## A big trance synth

`trancesaw` is seven saw waves tuned slightly apart, like the Roland JP-8000's Super Saw:

    note "0 3 7 5" # sound "trancesaw" # pF "duck" 0.3 # fadeTime 0.2

- `pF "spread"` is how far apart they are tuned (0.4 to start with). It is sour near 1
- `pF "sides"` is how loud the six outer waves are (0.7)
- `pF "width"` is how far left and right they sit (0.8)
- `pF "duck"` is how far the sound dips on every beat, to make way for the kick (0)

`riser` is the rush of air before a drop. Play one long note that ends where the drop starts:

    slow 8 $ note "0" # sound "riser" # legato 1 # room 0.3 # size 0.85

It is soft noise, different in each ear, that comes out of nothing, gets brighter, rushes in
over the second half and stops dead.

- `pF "risefrom"` and `pF "riseto"` are where the brightness starts and ends, in Hz (300 and 9000)
- `pF "jet"` is how much it rings like a plane going over (0.5). 0 is plain air
- `pF "late"` is how long it waits before rushing in (5). Lower numbers bring it in sooner
- `pF "clearlows"` cuts its rumble away in the last moments, up to this many Hz, so the drop's
  bass lands in empty space (40, which leaves it alone). 110 kept the whoosh full; 300 was too thin

It rings at a quarter of its brightness, so set `riseto` to four times a note in the song's key.
"Dance music" in [docs/mixing.md](docs/mixing.md) has what worked.

## Finish the whole mix

`pF "finish"` makes a song fuller and louder, as mastering does. It brings up the quiet
detail, moves the lowest notes to the middle, and keeps the loudest moments from crackling.
Set it from 0 (off) to 1 on `d1`, and it works on every channel:

    d1 $ sound "bd*4" # pF "finish" 0.85

It starts with the first sound on `d1`. If `d1` comes in later than the rest, add a silent
sound to it, so the start is finished too: `stack [..., sound "bd" # gain 0]`.

## Learn from a finished song

With the listening tools installed (`scripts/install.sh --listen`), take a recording of a
whole song apart:

    uv run python -m agentic_music.listen song.m4a

It finds the tempo and the bars, splits the song into drums, bass line, voice and the rest,
and prints its sections: where the kick, claps and hats play, how loud and how wide each part
is, and what changes over the eight bars before each drop. The section names are a rough
guess. Silence at the start of the recording doesn't matter. Nothing leaves your computer.

It also prints the key, and the chord in each bar of every section, with each chord's place in
the key in brackets: `Em Em C D  (i i bVI bVII)`. Small letters are minor chords. Those numbers
let you compare songs in different keys. Bass notes are shown where they aren't the chords' own.

Its limits: one chord a bar, major and minor chords only, and one key for the whole song, so a
song that changes key reads against the key it spends longest in. A sound that slides in pitch,
like a rising synth in a build, gives chords that mean nothing. It assumes normal tuning.

To look closer at one part, give a script in `measure/` the song and the first and last bar:

| Command | What it shows |
|---|---|
| `uv run python -m measure.width song.m4a 38 54` | Where the width comes from, by part and by pitch |
| `uv run python -m measure.synths song.m4a 38 54` | How bright and wide the synths are, and how far they dip on each kick |
| `uv run python -m measure.bass song.m4a 38 54` | The bass line's tone, its notes, and where they fall against the kick |
| `uv run python -m measure.melody song.m4a 30 38 4` | The sung tune, note by note. The last number is the key note, counting C as 0 |

The first run on a song takes a few minutes and saves the split parts beside it.

Claude uses these in a loop to improve your song: play a version, record it while you listen,
measure it against the lessons in `docs/`, change what falls short, and measure again. See
"Making a song better" in `AGENTS.md`.

## Record

Save what the engine is playing to a WAV file, from another terminal:

    python3 -m agentic_music.record ~/Music/song.wav

Ctrl-C stops the recording, and the music keeps playing. Add `--seconds 80` to stop
by itself. An existing file is never overwritten.

## Find the notes in a recording

These are cleaned-up versions of the scripts Claude wrote for our recordings. They run on
your Mac and upload nothing. Convert the recording first, then pick the script that fits:

    afconvert -f WAVE -d LEI16@16000 -c 1 memo.m4a memo.wav
    python3 -m transcribe.voice memo.wav

| Script | For | How it finds the notes |
|---|---|---|
| [`transcribe/whistle.py`](transcribe/whistle.py) | Whistling | The loudest frequency in an FFT, snapped to the nearest note like Auto-Tune, after allowing for a whistle that's a bit sharp or flat |
| [`transcribe/voice.py`](transcribe/voice.py) | Humming and singing | YIN: how long the sound takes to repeat |
| [`transcribe/guitar.py`](transcribe/guitar.py) | Guitar, pluck by pluck | Jumps in volume, then YIN, plus an FFT of what is ringing |
| [`transcribe/solo.py`](transcribe/solo.py) | Guitar solos with bends | The loudest frequency in the lead's range, followed over time |

They share [`transcribe/audio.py`](transcribe/audio.py), which has the FFT and YIN. They print
times and notes, not a finished pattern: fitting those to a beat is still up to you and
Claude. Expect some wrong notes, and change the limits in the script to suit your recording.

## Test

These play no notes, but `test_engine` starts SuperCollider on the current sound
output. The engine must not be running:

    python3 -m unittest
