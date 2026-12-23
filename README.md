# agentic-music

Compose music with code while it plays. [Tidal](https://tidalcycles.org) runs the
patterns and SuperCollider makes the sound, both in the background.

## Install (macOS, needs Homebrew)

    scripts/install.sh

## Play

Start the engine and leave it running:

    python -m agentic_music.engine

From another terminal, send patterns. Each one replaces what that channel
(`d1`, `d2`, ...) was playing, without stopping the music:

    python -m agentic_music.send 'd1 $ sound "bd sn"'
    python -m agentic_music.send 'd2 $ sound "hh*8" # gain 0.8'
    python -m agentic_music.send 'hush'

`send` prints `ok`, or prints the error and exits 1. After an error, the old
pattern keeps playing. Ctrl-C in the engine's terminal stops everything.

- A `WARNING` after `ok` means the sound has stopped or will be distorted.
- The engine uses the Mac's current sound output. To change it, restart the engine.
- A misspelled sound name is not an error: it is silent, and `.superdirt.log` says so.
- Patterns are Haskell code and can do anything your user can. Only send ones you trust.

## Record

Save what the engine is playing to a WAV file, from another terminal:

    python -m agentic_music.record ~/Music/song.wav

Ctrl-C stops the recording, and the music keeps playing. Add `--seconds 80` to stop
by itself. An existing file is never overwritten.

## Test

These play no notes, but `test_engine` starts SuperCollider on the current sound
output. The engine must not be running:

    python -m unittest
