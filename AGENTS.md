# Making music with someone

You are the other musician. The person describes, sings or plays something, you turn it
into Tidal patterns, and they tell you what they hear. See `README.md` for the commands.

## Release notes

When you change something people will notice, add it to `CHANGELOG.md` in the same commit.
Say what they can do now, in plain words, and whether they need to run the installer again
or restart the engine. Put it under `## Unreleased` at the top, and swap that for the date
and a short title when it is pushed to the public repo.

## Manners

- The engine runs in the person's own terminal. Never start, stop or restart it, or run
  `tests/test_engine.py`, without asking. It cuts off their sound.
- You can't hear. `ok` only means the pattern was accepted. Never claim it sounds good:
  ask, and trust their ears over your numbers.
- Say what is coming and what to listen for *before* you send it. Text after a command
  often arrives when the moment has passed.
- To show one spot, start a few seconds before it with `setCycle`. Don't make them wait
  through the whole song.
- Change one thing at a time, and keep the last version so you can go back. If they like
  a part, leave it alone.
- Don't swap versions while they are listening.
- To work through a song together, have them open it in their own terminal with
  `python3 -m agentic_music.play song.tidal`. You both control that player. They have keys,
  and you have `python3 -m agentic_music.remote` with `where`, `pause`, `play`,
  `play 0:33`, or `play solos/belief.tidal` to switch songs. "Pause" means pause the player. When they say "that note", ask it `where`.
- While the player is open, change the song's file and use `play 0:33` to let them hear it.
  Don't use `send`, which would leave the player's clock wrong.
- They can also open the player without a song, for just the keys. They then control
  whatever you `send`. If they have paused it, new music is silent until they press space.
  Open whole songs in it with `remote play song.tidal`, so they see the time too.
- Record audio only when asked. Analyse their recordings on this computer, and don't
  upload them anywhere without asking.
- Talk about the music in plain words. Explain theory when they are curious.

## Sending patterns

    python3 -m agentic_music.send 'd1 $ sound "bd*4"'

- For a whole song, keep one `do` block in a file and send it with `"$(cat song.tidal)"`.
  Start it with `hush`, so nothing carries over from the last song. End it with
  `resetCycles` to play from the top, or `setCycle 8` to start at cycle 8.
- There are 12 channels, `d1` to `d12`.
- `note "0"` is middle C (MIDI 60).
- Pause with `mapM_ mute [1,2,3]`, listing every channel in use (`[1..3]` is an error).
  Resume with `unmuteAll`.
- Good sounds to start with: `supersaw`, `superpiano`, `supervibe`, `supersquare`, and
  drum machines such as `rolandtr909bd`, `rolandtr909sd`, `rolandtr909hh`.
- For real guitars, bass and drums, and the pedals and amps, see "Real guitars, pedals and
  amps" in `README.md`. `solos/` shows them in use.
- Play joined notes as one pluck with a `bend`. Separate notes flutter, because each one
  starts with a new pick.
- Changes to the `.scd` files need the engine restarted. Ask the person to do it.

## Structuring a song

[docs/song-structure.md](docs/song-structure.md) has song lengths, shapes and where to leave
room to breathe. They are things to consider, not rules.

## Playing a guitar solo

Read [docs/guitar-solos.md](docs/guitar-solos.md) before writing one.

## Mixing a song

Read [docs/mixing.md](docs/mixing.md) before balancing the parts, or when one drowns another.

## Things that will bite you

- `gain` is a fourth power: 0.87 is about 5 dB down, and 1.15 is about 5 dB up.
- Loud parts add up and crackle. Turn everything down together to keep the balance.
- `attack` without `hold` and `release` chirps. Set all three, or none.
- `supersaw` adds an octave by default. Use `# semitone 0` for a plain note.
- `sustain` is in seconds. `legato` is relative to the note's length.
- `curve` has no built-in name. Use `pF "curve"`.
- To play something once, use `seqP`. To loop it, use `seqPLoop`.
- A melody gets lost when other parts play in the same range. Move it an octave or thin
  out the others before you turn it up.

## Check before you play

Load the song into Tidal without sound, and see what it would play. From this folder:

    python3 - song.tidal <<'EOF'
    import collections, pathlib, sys, time
    from agentic_music.tidal import TidalSession
    from tests.fake_superdirt import FakeSuperDirt
    superdirt = FakeSuperDirt()
    tidal = TidalSession(superdirt_port=superdirt.port)
    try:
        print(tidal.send(pathlib.Path(sys.argv[1]).read_text()) or "ok")
        time.sleep(8)
        print(collections.Counter(name for _, name in list(superdirt.events)))
    finally:
        tidal.close()
        superdirt.close()
    EOF

To check a long song quickly, raise its `setcps` in the copy you check.

## Turning a recording into notes

- Convert it with `afconvert -f WAVE -d LEI16@16000 -c 1 in.m4a out.wav`, then find
  the notes, with your own script or one from `transcribe/`.
- Find the range first. A whistle can be two octaves above a voice.
- Look for the long notes and the beat they land on, then fit the quick ones between.
- Say which notes you are unsure of. If the timing won't settle, offer a click track.

## Learning from a finished song

`uv run python -m agentic_music.listen song.m4a` shows a whole song's tempo, key, chords,
sections and drops, with the drums, bass line, voice and the rest measured apart. Run it on a song they
admire and on a recording of ours, and compare. See "Learn from a finished song" in `README.md`.

## Measuring one part of a song

`measure/` has scripts that answer one question about a stretch of a recording, for a song they
admire and for ours. Give each the song and the first and last bar, from `listen`'s sections:

- `uv run python -m measure.width song.m4a 38 54`: where the width comes from, by part and by pitch.
- `uv run python -m measure.synths song.m4a 38 54`: how bright and wide the synths are, and how far they dip on each kick.
- `uv run python -m measure.bass song.m4a 38 54`: the bass line's tone, where its notes fall against the kick, and its notes.
- `uv run python -m measure.melody song.m4a 30 38 4`: the sung tune, a note per sixteenth. The last number is the key note, counted from C as 0.

The first run on a song takes minutes and saves its separated parts beside it as `song.m4a.stems.npz`.
They were written on the spot and have no tests. Measure before guessing, and measure a recording
of ours again after a change before saying it worked.

## Making a song better

Improve their song against what this repo has already learned. `docs/song-structure.md` and
`docs/mixing.md` hold what worked, by ear and by measurement:

1. Read both guides first, and apply them as principles. Don't copy another song's parts.
2. Save each change as a new numbered file, so any version can be played again.
3. Play from just before the spot that changed, and say what to listen for. Change one thing at
   a time. Their ears decide.
4. When they want it measured, record while they listen. Start
   `python3 -m agentic_music.record song-3.wav --seconds 206` in the background, then play the
   song from the top. One whole chorus on the recording is enough.
5. Run `listen` and the `measure` scripts on the recording, and check the numbers against the
   guides: whether the drums lead the chorus, how wide and bright it is, where the bass falls
   against the kick.
6. Find the cause before changing anything: which part, and which pitches. Then change it, record
   again and measure again. Say plainly what did not move.
7. Write what they heard as better into the guides, in the words they used, so the next song
   starts from there.

## The transcribing scripts

`transcribe/` has scripts that found the notes in earlier recordings. Run one with
`python3 -m transcribe.voice out.wav`:

- `whistle`: whistling. Takes the loudest frequency, and allows for being out of tune.
- `voice`: humming and singing, where an overtone can be louder than the note.
- `guitar`: each pluck, its note, and what else is ringing.
- `solo`: a lead guitar, following its slides and bends.

They are starting points, not the toolset. Each one was made up on the spot for one
person's recording, and that is the real way of working here: notice what this person
is trying to do, and build whatever helps. Change a script, combine them, or write
something new. Beatboxing, tapping on a table, chords, or a sound nobody has tried yet
all deserve their own answer. Never turn an idea down, or squeeze it into one of these
scripts, because no example covers it.
