"""Splits a song into its drums, bass line, voice and the rest, with Demucs. Runs on this computer."""
import functools

import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model

RATE = 44100  # what the model was trained on
NAMES = {"drums": "drums", "bass": "bassline", "vocals": "vocals", "other": "rest"}


@functools.cache
def model():
    loaded = get_model("htdemucs")
    loaded.eval()
    return loaded


def separate(audio):
    """audio: left and right columns at RATE. Returns the same shape for each part."""
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    with torch.no_grad():
        # no random shift, so the same recording always gives the same answer
        parts = apply_model(model(), torch.from_numpy(audio.T.copy())[None], device=device, shifts=0)[0]
    return {NAMES[name]: part.cpu().numpy().T for name, part in zip(model().sources, parts)}
