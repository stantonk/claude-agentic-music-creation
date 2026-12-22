#!/bin/bash
# Installs what the live engine needs: SuperCollider, SuperDirt and Tidal (macOS).
#
#   scripts/install.sh --check   report what is installed; changes nothing
#   scripts/install.sh           install whatever is missing
#
# Safe to re-run. It never uses sudo or edits your shell config.
# SuperDirt, Vowel and Dirt-Samples are installed with Quarks, SuperCollider's
# built-in package manager. If you already have them, Quarks switches them to
# the versions below.
#
# To undo:
#   in SuperCollider, run Quarks.uninstall("SuperDirt"), and the same for
#   "Vowel" and "Dirt-Samples", then delete their folders in $QUARKS
#   brew uninstall --cask supercollider; brew uninstall ghcup
#   delete .tidal-env in this repo
#   delete ~/.ghcup and ~/.cabal, if you use Haskell for nothing else
set -euo pipefail

GHC_VERSION=9.8.2 # newest GHC that Tidal 1.10.3 lists as tested
CABAL_VERSION=3.16.1.0
TIDAL_VERSION=1.10.3

# Exact commits, so that every install gets the same versions.
SUPERDIRT_COMMIT=c7f32998572984705d340e7c1b9ed9ad998a39b6 # v1.7.4
VOWEL_COMMIT=ab59caa870201ecf2604b3efdd2196e21a8b5446
SAMPLES_COMMIT=c74fc80f8db8038f6a33648ffef5ac00a07ad402

REPO="$(cd "$(dirname "$0")/.." && pwd)"
QUARKS="$HOME/Library/Application Support/SuperCollider/downloaded-quarks"
SCLANG=/Applications/SuperCollider.app/Contents/MacOS/sclang
GHC="$HOME/.ghcup/bin/ghc-$GHC_VERSION"
CABAL="$HOME/.ghcup/bin/cabal-$CABAL_VERSION"
TIDAL_ENV="$REPO/.tidal-env" # tells GHC where this project's Tidal is

has_supercollider() { [ -x "$SCLANG" ]; }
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

# Asks SuperCollider whether it can see SuperDirt. Makes no sound.
superdirt_loads() {
  has_supercollider &&
    run_sclang 60 "if('SuperDirt'.asClass.notNil) { 0.exit } { 1.exit };" >/dev/null 2>&1
}

has_all_quarks() {
  has_quark Vowel "$VOWEL_COMMIT" &&
    has_quark Dirt-Samples "$SAMPLES_COMMIT" &&
    has_quark SuperDirt "$SUPERDIRT_COMMIT" &&
    superdirt_loads
}

# SuperDirt goes last so that it uses the pinned Vowel and Dirt-Samples.
# Quarks can report success after a failed download, so check the result.
install_quarks() {
  echo "==> Installing SuperDirt, Vowel and Dirt-Samples with Quarks"
  run_sclang 0 "
    try {
      Quarks.install(\"Vowel\", \"$VOWEL_COMMIT\");
      Quarks.install(\"Dirt-Samples\", \"$SAMPLES_COMMIT\");
      Quarks.install(\"SuperDirt\", \"$SUPERDIRT_COMMIT\");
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

install_all() {
  if ! command -v brew >/dev/null; then echo "ERROR: Homebrew is required." >&2; exit 1; fi
  if ! xcode-select -p >/dev/null; then
    echo "ERROR: run 'xcode-select --install' first." >&2
    exit 1
  fi

  # Sound
  has_supercollider || brew install --cask supercollider
  has_all_quarks || install_quarks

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
  report "SuperDirt loads in SuperCollider" superdirt_loads
  report "ghcup" has_ghcup
  report "GHC $GHC_VERSION" has_ghc
  report "cabal $CABAL_VERSION" has_cabal
  report "Tidal $TIDAL_VERSION loads in GHC" has_tidal
  return $MISSING
}

case "${1:-}" in
  --check) check_all ;;
  "") install_all; echo; check_all ;;
  *) echo "usage: $0 [--check]" >&2; exit 2 ;;
esac
