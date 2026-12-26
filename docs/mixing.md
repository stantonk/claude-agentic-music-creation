# Mixing

These come from mixing a rock trio (one guitar, bass and drums) by ear, plus some reading. Like
everything here, they are things to consider, not rules.

## What worked by ear

1. **Clear space before changing the volume.** When one part drowns another, they are often
   sharing the same notes. The guitar was turned down again and again and still covered the band.
   What fixed it was taking out its lows and standing it to one side.
2. **Give each player a spot.** Kick and snare in the middle, guitar partway to one side, bass
   partway to the other. The kick and snare felt weak when they were moved out to the side.
3. **Don't only turn things down.** Bring the others up too, or the whole song ends up too quiet.
4. **Turning an amp down doesn't tame it.** `ampvolume` comes after the distortion, so a guitar
   can be quieter and still roar.
5. **A trio is a trio.** Don't double the guitar or add an organ to make it bigger.

## Settings to start from

| Part | Setting |
|---|---|
| Guitar through an amp | `pF "lowcut" 100 # pF "place" (-0.4)` |
| Bass | `pan 0.7`, with any deep layer under it left in the middle |
| Kick and snare | `pan 0.5` |
| Hi-hat | `pan 0.4` |

- Use `place` for a guitar with an amp. `pan` comes before the amp, and the distortion evens the
  two sides out again.
- `ampvolume` is a plain volume: half is 6 dB down. `gain` is a fourth power: 1.15 is about 5 dB up.
- Raise the bass and drums by the same amount to keep their balance with each other, and listen
  for crackling.
- A single speaker blends left and right together, so ask what they are listening on.

## Dance music

From mixing one trance song by ear, comparing versions at the same loudness:

- **Finishing made the clearest difference.** `pF "finish"` made the song fuller. 1 was slightly too loud,
  and 0.85 was right.
- **Small touches were hard to hear.** Brighter synths, a click on the kick, a ride and extra
  percussion, all at once, made no clear difference before the song was finished.
- **Width was easy to hear.** Two professional tracks were about twice as wide as ours above the
  bass. Play each big synth twice, with `pF "width" 0` and `pan 0` on one and `pan 1` on the
  other, tuned slightly apart (`pF "spread"`). Keep the kick, the bass and one copy of the
  tune in the middle.
- **Brighten and widen together.** In the same version we opened up the synths' filters, added
  cymbals at the sides and turned the low bass down. It was clearly better, but we didn't
  try each change alone.
- **Keep side cymbals together.** A ride on the right, in the gaps between the left one's taps,
  sounded out of time. Taking turns being louder still felt odd. The same steps and the
  same accents, at `pan 0.25` and `0.75`, fixed it.
- **A riff beats a scale.** This is about the tune, not the mix, but it made a big difference. A
  tune that walked up and down the scale sounded like music theory. Mostly one note, in a
  bouncy rhythm, repeated while the chords changed under it, made it danceable. Leave a
  short stop before it.
- **A whoosh comes out of nothing.** Noise that could be heard through the whole build sounded like
  static, and a narrow band of it sounded like wind. `riser` starts silent and rushes in.
  `pF "late" 2` over an eight-bar build was right. Over the last two bars only, it was far too late.
- **Tune the whoosh to the song.** Its ring clashed until it ended on the note the rising synth
  was heading for (`pF "riseto"` is four times that note's frequency). Ending high sounded whistly.
- **The rising synth drives the build.** The whoosh is the icing, and must stay quieter. The synth
  has to grow louder as well as higher: one long note can't, so play a note per bar, each louder,
  with `accelerate` carrying the pitch on.
- **Synth in the middle, whoosh at the sides.** `pF "width" 0` on the rising synth, like a rocket
  going up with the air rushing past. Run the whoosh right into the drop, so the crash caps it.
- **A long note only plays from its start.** Starting the song halfway through the build skips
  the whoosh. Replay from where it begins.
- **Drums lead the drop.** In a song we admired, the drums were 4 to 5 dB above the synths and
  bass after the drop. Ours were 1 dB under. Turn the synths and bass down about 4 dB in the drops
  (`|* gain 0.89`) and leave the drums alone, so nothing gets louder and nothing crackles.
- **Let the synths pump.** Theirs dipped 6 to 8 dB on each kick, and ours 2 dB. In the drops,
  `pF "duck"` went to 0.6 on the lead and sides, 0.7 on the arp, 0.85 on the chords, and 0.4 on
  the rolling bass.
- **Keep the deep lows empty before the drop.** `# hpf 100` on the whoosh lets the first kick
  land in empty space. At 150 the whoosh sounded thin.
- **The whoosh fills the deep lows in the last beat,** when it is loudest. `pF "clearlows" 110`
  cuts them only at the very end. At 300 the whoosh wasn't prominent enough.
- **The bass stays out of the kick's way.** In three songs we admired, the bass was silent on
  every kick, filled the space between, and held one low note per chord. Ours played on the kicks,
  in short stabs that jumped an octave, and was heard as a bit cheesy. An off-beat bass on one
  held note (`note ("[~ 0]*4" + roots)`), with the same sound, was heard as better.
- **Loud parts in the middle swamp the sides.** Chord stabs hard left and right did not widen a
  chorus at all when measured, because the tune, piano and drone in the middle were much louder.
  Playing the tune itself at both sides as well (`pan 0` and `pan 1`, one copy `|+ note 0.05`),
  with the middle copy and the piano turned down, took the sides from about 10 dB under the middle
  to about 5, and was heard as definitely better. Measure a recording before saying it is wider.
- **Opening `lpf` does not brighten `trancesaw`.** It has little up there to let through. Hats added
  more air than the filters did.
- **Dropping the chords in the last bar** took too much away in this song. It may suit another.
- **Match the loudness before comparing.** The louder version nearly always seems better.
- **Take parts away to check them.** Playing only the kick and bass, then bringing the rest back,
  showed that the bass could be heard.

From reading. The song already did some of this, but we haven't compared it with and without:

- [Dip the synths on each kick](https://tracksensei.com/blog/how-to-mix-trance). The chords dip a
  lot (`pF "duck" 0.8`) and the lead a little (0.25). The bass rests on the kick instead.
- [Leave half a beat to a beat of near silence before a drop](https://tracksensei.com/blog/how-to-mix-trance).
  Everything rests for the last beat, apart from the echoes.

Not tried yet:

- [Make every section grow](https://www.soundonsound.com/people/armin-van-buuren), with
  automation and hidden layers. We only tried slowly brightening the synths, which was hard to hear.
- [Cut the lows from the reverb](https://tracksensei.com/blog/how-to-mix-trance), and turn it down
  just before the drop.

## Sounds that came out cheesy

The sound of each instrument matters more than its level. On one pop song, five rounds of balance,
width and borrowed parts were not heard as any improvement. What was heard, straight away, was
which sounds were fake.

- A saw synth with a vowel filter, held in chords as an "ahhh" choir, was heard as horns.
- `superhammond` with vibrato, used as a whistle, was heard as cheesy.
- A lead guitar with vibrato playing a sung pop tune over bright piano was heard as cheesy. The
  choir and the whistle were still playing, so some of that may have been theirs.
- Liked so far: `trancesaw` as a lead and a pad, `grandpiano` stabs with 909 drums and a `supersaw`
  bass, and the `riser`.

A guess from these, not yet tested: a synth standing in for a voice, a choir or a whistle is what
makes a song sound like video game music. Let a synth be a synth, and use a recorded instrument
when the part needs a real one.

Matching a favourite song by a few numbers is not enough. Its kick was deeper and longer than the
909's, and a kick chosen to match its pitch and length alone (`yamaharm50bd` with `n 92`) was
"directionally closer, but not the same", and the 909 was preferred to it. Matching the whole shape
(loudness from deep to bright, every 10 ms) found `rolandr70bd` with `n 13`: played next to the
favourite's own kick, lifted out of the song, the real one still won, "but both are good". That kick
is a hard knock around 200 to 400 Hz for 20 ms, then a hum at 30 to 55 Hz held level for 0.2 s and
cut off sharply.

The same shape matching failed on the backbeat. The favourite's is closer to a snare than a clap,
and the nearest snare by shape (`rolandddr30sd` with `n 6`, `speed 0.8`) was not liked, while the
909 clap, twice as far off by the numbers, was "good" beside the real one.

Measurements offer choices. Ears pick, and each song gets the drums that suit it.

When a song isn't working, don't paste in what worked on another song. Play each sound alone and
ask which ones are bad.

## How one favourite keeps its kick clear

Measured in the synths of both drops of a favourite (126 BPM, the one whose drop hits hardest),
against both drops of our trance song:

| | The favourite | Ours |
|---|---|---|
| Dip on each kick | 12 to 15 dB, back up over half a beat | 7 dB |
| Above 8 kHz | about 7 dB more | duller, heavy from 500 Hz to 2 kHz |
| 100 to 250 Hz | spread wide | nearly all in the middle |
| Where synth notes start | only between the kicks | on the kicks too |

Its synths get out of the way of every kick twice over: they duck hard, and no note starts on a
kick. A second favourite does neither (a 1 to 2 dB dip, notes on the kick, a darker top) and is
still liked, so this is one way to make a drop hit, not a rule. Not yet tried in a song of ours.

## From reading

Only the first of these has been tried here, at 100 Hz.

- [Cut the guitar's lows](https://musicproductionwiki.com/articles/how-to-mix-a-rock-band) at 80 to
  100 Hz for classic rock, and 120 to 150 Hz for heavier styles.
- [Leave the bass some upper tones and a little drive](https://majormixing.com/how-to-mix-rock-music-mixing-tips-and-tricks/),
  or it disappears on small speakers.
- [Make the snare the loudest drum](https://majormixing.com/how-to-mix-rock-music-mixing-tips-and-tricks/).
  If it vanishes, the guitars are usually in its space.

## Working on it together

- Change one thing, then replay the same few seconds, starting just before the full band comes in.
- Ask which part is too loud or too quiet. "It's too quiet" can mean the song or one player.
- When the balance is right, leave it alone.
