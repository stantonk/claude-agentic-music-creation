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
