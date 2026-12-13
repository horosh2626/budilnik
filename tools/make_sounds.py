"""Создаёт предустановленные звуки в папке sounds: python tools/make_sounds.py"""

import math
import struct
import wave
from pathlib import Path

RATE = 22050
FOLDER = Path(__file__).resolve().parent.parent / "sounds"


def tone(frequency, seconds, fade=False):
    """Синусоида. fade плавно гасит звук, как у колокольчика."""
    count = int(RATE * seconds)
    samples = []
    for i in range(count):
        volume = math.exp(-4 * i / count) if fade else 1
        # Короткое нарастание и спад убирают щелчки на стыках
        volume *= min(1, i / 200, (count - i) / 200)
        samples.append(volume * math.sin(2 * math.pi * frequency * i / RATE))
    return samples


def silence(seconds):
    return [0.0] * int(RATE * seconds)


SOUNDS = {
    "beep": (tone(880, 0.15) + silence(0.1)) * 3 + silence(0.5),
    "bell": tone(1047, 1.2, fade=True) + tone(784, 1.4, fade=True),
    "melody": [s for note in (523, 659, 784, 1047, 784, 659) for s in tone(note, 0.3, fade=True)]
    + silence(0.4),
}


def main():
    FOLDER.mkdir(exist_ok=True)
    for name, samples in SOUNDS.items():
        with wave.open(str(FOLDER / f"{name}.wav"), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(b"".join(struct.pack("<h", int(s * 20000)) for s in samples))


if __name__ == "__main__":
    main()
