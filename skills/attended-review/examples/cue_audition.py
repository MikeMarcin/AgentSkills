"""Print a single multiple-choice audition with synthetic tones."""
import json
from mixed_audio import clip


def audition():
    options, media = [], []
    for label, frequency in [("A – low", 330), ("B – high", 660)]:
        sound, waveform = clip(frequency)
        options.append(label)
        media.extend([{"kind": "audio", "label": label, "url": sound},
                      {"kind": "image", "label": label + " waveform", "url": waveform}])
    return {"schema_version": 3, "candidates": [{
        "id": "menu", "kind": "decision", "revision": "tones-1",
        "title": "Which pitch fits the menu confirmation?",
        "criteria": ["Pick one clear, gentle tone or reject both.",
                     "Use Record a sound to demonstrate a different idea."],
        "options": options, "media": media}]}


if __name__ == "__main__":
    print(json.dumps(audition()))
