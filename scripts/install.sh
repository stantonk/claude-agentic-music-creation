#!/bin/bash
# Installs what the live engine needs: SuperCollider, SuperDirt, Tidal, and
# better sounds than the stock samples (macOS).
#
#   scripts/install.sh --check   report what is installed; changes nothing
#   scripts/install.sh           install whatever is missing
#   scripts/install.sh --listen  also install the tools that take recordings apart (optional, about 900 MB)
#
# Safe to re-run. It never uses sudo or edits your shell config.
# SuperDirt, Vowel, Dirt-Samples and tidal-drum-machines are installed with
# Quarks, SuperCollider's built-in package manager. If you already have them, Quarks switches them to
# the versions below.
#
# To undo:
#   in SuperCollider, run Quarks.uninstall("SuperDirt"), and the same for
#   "Vowel", "Dirt-Samples" and "tidal-drum-machines", then delete their
#   folders in $QUARKS
#   delete $PLUGINS and $INSTRUMENTS
#   brew uninstall --cask supercollider; brew uninstall ghcup
#   delete .tidal-env in this repo
#   delete .venv in this repo, and ~/.cache/torch/hub/checkpoints, if you used --listen
#   delete ~/.ghcup and ~/.cabal, if you use Haskell for nothing else
set -euo pipefail

GHC_VERSION=9.8.2 # newest GHC that Tidal 1.10.3 lists as tested
CABAL_VERSION=3.16.1.0
TIDAL_VERSION=1.10.3

# Exact commits, so that every install gets the same versions.
SUPERDIRT_COMMIT=c7f32998572984705d340e7c1b9ed9ad998a39b6 # v1.7.4
VOWEL_COMMIT=ab59caa870201ecf2604b3efdd2196e21a8b5446
SAMPLES_COMMIT=c74fc80f8db8038f6a33648ffef5ac00a07ad402
DRUMS_COMMIT=6577395a4d05031728ced2ec3e5637fa89d8be48
DRUMS_URL=https://github.com/geikha/tidal-drum-machines.git # states no licence

# Synths and effects. Use the release that matches the SuperCollider version.
PLUGINS_URL=https://github.com/supercollider/sc3-plugins/releases/download/Version-3.14.1/sc3-plugins-3.14.1-macOS.zip
PLUGINS_SHA256=2bfaec480ae5cfb6fade96e1fb7ed4aac3d5e6b66ed7d3cdde6576d7b926f972

GITHUB=https://github.com
REPO="$(cd "$(dirname "$0")/.." && pwd)"
QUARKS="$HOME/Library/Application Support/SuperCollider/downloaded-quarks"
PLUGINS="$HOME/Library/Application Support/SuperCollider/Extensions/SC3plugins"
INSTRUMENTS="$HOME/Library/Application Support/SuperCollider/real-instruments"
SCLANG=/Applications/SuperCollider.app/Contents/MacOS/sclang
GHC="$HOME/.ghcup/bin/ghc-$GHC_VERSION"
CABAL="$HOME/.ghcup/bin/cabal-$CABAL_VERSION"
TIDAL_ENV="$REPO/.tidal-env" # tells GHC where this project's Tidal is

has_supercollider() { [ -x "$SCLANG" ]; }
# The versions are pinned in uv.lock.
has_listen() { [ -x "$REPO/.venv/bin/python" ] && "$REPO/.venv/bin/python" -c 'import librosa, demucs' 2>/dev/null; }
has_ghcup() { command -v ghcup >/dev/null; }
has_ghc() { [ -x "$GHC" ]; }
has_cabal() { [ -x "$CABAL" ]; }

# has_quark NAME COMMIT
has_quark() {
  [ -d "$QUARKS/$1/.git" ] &&
    [ "$(git -C "$QUARKS/$1" rev-parse HEAD 2>/dev/null)" = "$2" ]
}

# Loads Tidal in GHC, rather than only checking that files exist.
has_tidal() {
  has_ghc && [ -f "$TIDAL_ENV" ] && grep -q "$TIDAL_VERSION" "$TIDAL_ENV" &&
    "$GHC" -package-env "$TIDAL_ENV" -package base \
      -e 'import Sound.Tidal.Context' >/dev/null 2>&1
}

# run_sclang SECONDS CODE: runs SuperCollider code without opening a window.
# After an error SuperCollider waits instead of quitting, so stop it after
# SECONDS (0 means no limit).
run_sclang() {
  local script result=0
  script="$(mktemp -t agentic-music)"
  echo "$2" >"$script"
  perl -e 'alarm shift; exec @ARGV' "$1" "$SCLANG" "$script" </dev/null || result=$?
  rm -f "$script"
  return $result
}

# class_loads NAME: asks SuperCollider whether it can see a class. Makes no sound.
class_loads() {
  has_supercollider &&
    run_sclang 60 "if('$1'.asClass.notNil) { 0.exit } { 1.exit };" >/dev/null 2>&1
}

has_all_quarks() {
  has_quark Vowel "$VOWEL_COMMIT" &&
    has_quark Dirt-Samples "$SAMPLES_COMMIT" &&
    has_quark SuperDirt "$SUPERDIRT_COMMIT" &&
    has_quark tidal-drum-machines "$DRUMS_COMMIT" &&
    class_loads SuperDirt
}

# MdaPiano is one of the plugins; SuperDirt's superpiano uses it.
has_plugins() { [ -d "$PLUGINS" ] && class_loads MdaPiano; }

# SuperDirt goes last so that it uses the pinned Vowel and Dirt-Samples.
# Quarks can report success after a failed download, so check the result.
install_quarks() {
  echo "==> Installing SuperDirt and its samples with Quarks"
  run_sclang 0 "
    try {
      Quarks.install(\"Vowel\", \"$VOWEL_COMMIT\");
      Quarks.install(\"Dirt-Samples\", \"$SAMPLES_COMMIT\");
      Quarks.install(\"SuperDirt\", \"$SUPERDIRT_COMMIT\");
      Quarks.install(\"$DRUMS_URL\", \"$DRUMS_COMMIT\");
      0.exit;
    } { |error|
      error.reportError;
      1.exit;
    };" || true
  if ! has_all_quarks; then
    echo "ERROR: Quarks did not install everything; see the output above." >&2
    exit 1
  fi
}

install_plugins() {
  local tmp
  if [ -e "$PLUGINS" ]; then
    echo "ERROR: $PLUGINS exists but SuperCollider can't load it." >&2
    echo "Move it out of the way, then re-run this script." >&2
    exit 1
  fi
  echo "==> Downloading sc3-plugins"
  tmp="$(mktemp -d)"
  curl -fL --progress-bar -o "$tmp/plugins.zip" "$PLUGINS_URL"
  if ! echo "$PLUGINS_SHA256  $tmp/plugins.zip" | shasum -a 256 -c - >/dev/null; then
    echo "ERROR: the sc3-plugins download doesn't match its checksum." >&2
    exit 1
  fi
  unzip -q "$tmp/plugins.zip" -d "$tmp/SC3plugins"
  mkdir -p "$(dirname "$PLUGINS")"
  mv "$tmp/SC3plugins" "$PLUGINS"
  rm -r "$tmp"
}

# each_instrument COMMAND: runs COMMAND LABEL REPOSITORY COMMIT PATTERN... for each set
# of real instrument recordings. All are free to make music with. They are public domain,
# except the Rhodes, which is CC BY 4.0. The patterns choose the files worth having,
# because the whole libraries are several times bigger.
each_instrument() {
  "$1" "rock drums" sfzinstruments/karoryfer.big-rusty-drums f07ce00df34a46b6b08375be56fe116cf15782bc \
    /Samples/kick_24/kick/ '/Samples/tom_*/center/' \
    /Samples/snare_14/center/ /Samples/snare_14/rimshot/ /Samples/snare_14/sidestick/ \
    /Samples/hihat_14/cl/ /Samples/hihat_14/lc/ /Samples/hihat_14/qo/ /Samples/hihat_14/open/ \
    /Samples/crash_17/cr/ /Samples/crash_sizzle_17/cr/ \
    /Samples/ride_22/rd/ /Samples/ride_22/bl/
  "$1" "jazz drums" sfzinstruments/virtuosity_drums 9f04cf9a734527edfbb0a4eee1f674e45bbf71bc \
    /Samples/mid/ /Samples/kickmic/kick/ /Samples/snaremic/snare/
  "$1" "two electric guitars" sfzinstruments/karoryfer.black-and-green-guitars b3b3249d37dc977a1a297bd2dc053e6d9b6b805c \
    '/Samples/*/ord/*_f_*.wav' '/Samples/*/stac/'
  "$1" "archtop guitar" sfzinstruments/karoryfer.shinyguitar 57243cca85277dbcc120ce17c6178032f93c80f3 \
    /Samples/
  "$1" "bass guitar" sfzinstruments/karoryfer.growlybass 4f483268fc66b5a6d5781d421c0d11b8d08d3fc6 \
    /sustain/ /staccato/ /scrape/
  "$1" "double bass" sfzinstruments/karoryfer.meatbass ac9e859564bda286ab5ec672d00ff1aa2fef2895 \
    /Samples/pizz/ /Samples/arco/
  "$1" "alto saxophone" sfzinstruments/karoryfer.weresax a4d756b21d2a573aca0d840cce7e71ba5effd4c6 \
    /Samples/
  "$1" "grand piano" sfzinstruments/SplendidGrandPiano 1c595d827b7fd7f0be3134aaed0f90b3662a09cf \
    /Samples/
  "$1" "Rhodes electric piano" sfzinstruments/jlearman.jRhodes3d 4508215a0ec6613a2af19d6f4dc7b329e0e7bba0 \
    /jRhodes3d-st/
  "$1" "orchestra" sgossner/VSCO-2-CE 440300901dfe9275fd84e0b7763af1f8443ae62e \
    /Strings/ /Woodwinds/ '/Brass/F Horn/' '/Brass/Tenor Trombone/' /Brass/Trumpet/ /Brass/Tuba/
  "$1" "tenor saxophone, harmonica, mallets and kalimba" sgossner/VCSL c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e \
    '/Aerophones/Reed Aerophones/Tenor Saxophone/' \
    '/Aerophones/Free Aerophones/Harmonica-Hohner-Super64/' \
    '/Idiophones/Struck Idiophones/Vibraphone/' '/Idiophones/Struck Idiophones/Marimba/' \
    '/Idiophones/Struck Idiophones/Glockenspiel/' '/Idiophones/Plucked Idiophones/Kalimba, Kenya/'
}

# has_instrument REPOSITORY COMMIT
has_instrument() {
  [ "$(git -C "$INSTRUMENTS/${1##*/}" rev-parse HEAD 2>/dev/null)" = "$2" ]
}

report_instrument() { report "$1" has_instrument "$2" "$3"; }

# Downloads only the files that match the patterns.
install_instrument() {
  local label="$1" repository="$2" commit="$3" folder="$INSTRUMENTS/${2##*/}" tmp
  shift 3
  if has_instrument "$repository" "$commit"; then return; fi
  if [ -e "$folder" ]; then
    echo "ERROR: $folder exists but isn't the expected version." >&2
    echo "Move it out of the way, then re-run this script." >&2
    exit 1
  fi
  echo "==> Downloading the $label"
  mkdir -p "$INSTRUMENTS"
  tmp="$(mktemp -d "$INSTRUMENTS/.download.XXXXXX")"
  git clone --quiet --filter=blob:none --no-checkout "$GITHUB/$repository" "$tmp"
  git -C "$tmp" sparse-checkout set --no-cone '/LICENSE*' '/README*' "$@"
  # One pack's settings would add line endings to its recordings, which ruins them.
  echo '* -text' > "$tmp/.git/info/attributes"
  git -C "$tmp" -c advice.detachedHead=false checkout --progress "$commit"
  mv "$tmp" "$folder"
}

install_all() {
  if ! command -v brew >/dev/null; then echo "ERROR: Homebrew is required." >&2; exit 1; fi
  if ! xcode-select -p >/dev/null; then
    echo "ERROR: run 'xcode-select --install' first." >&2
    exit 1
  fi

  # Sound
  has_supercollider || brew install --cask supercollider
  has_all_quarks || install_quarks
  has_plugins || install_plugins
  each_instrument install_instrument

  # Patterns
  has_ghcup || brew install ghcup
  has_ghc || ghcup install ghc "$GHC_VERSION"
  has_cabal || ghcup install cabal "$CABAL_VERSION"
  if ! has_tidal; then
    echo "==> Building Tidal"
    "$CABAL" update
    "$CABAL" install --lib "tidal-$TIDAL_VERSION" \
      --with-compiler="$GHC" --package-env="$TIDAL_ENV"
  fi
}

install_listen() {
  if ! command -v uv >/dev/null; then
    echo "ERROR: uv is required: https://docs.astral.sh/uv/" >&2
    exit 1
  fi
  echo "==> Installing the listening tools into .venv"
  (cd "$REPO" && uv sync --group listen)
}

# report LABEL COMMAND [ARGS...]
report() {
  local label="$1"
  shift
  if "$@"; then
    echo "  ok       $label"
  else
    echo "  MISSING  $label"
    MISSING=1
  fi
}

check_all() {
  MISSING=0
  report "SuperCollider" has_supercollider
  report "Vowel" has_quark Vowel "$VOWEL_COMMIT"
  report "Dirt-Samples" has_quark Dirt-Samples "$SAMPLES_COMMIT"
  report "SuperDirt" has_quark SuperDirt "$SUPERDIRT_COMMIT"
  report "tidal-drum-machines" has_quark tidal-drum-machines "$DRUMS_COMMIT"
  report "SuperDirt loads in SuperCollider" class_loads SuperDirt
  report "sc3-plugins load in SuperCollider" has_plugins
  each_instrument report_instrument
  report "ghcup" has_ghcup
  report "GHC $GHC_VERSION" has_ghc
  report "cabal $CABAL_VERSION" has_cabal
  report "Tidal $TIDAL_VERSION loads in GHC" has_tidal
  if has_listen; then
    echo "  ok       listening tools"
  else
    echo "  absent   listening tools (optional: scripts/install.sh --listen)"
  fi
  return $MISSING
}

case "${1:-}" in
  --check) check_all ;;
  "") install_all; echo; check_all ;;
  --listen) install_all; install_listen; echo; check_all ;;
  *) echo "usage: $0 [--check | --listen]" >&2; exit 2 ;;
esac
