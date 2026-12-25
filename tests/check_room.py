"""Check that every exercise gets the room it asks for, at the foot of a page too.

Renders 30 exercises of different lengths with `answer-space: 2in`,
and measures the blank space after each one in the PDF.
Needs Quarto, a TeX distribution and poppler's pdftotext.

Usage: python3 tests/check_room.py
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASKED = 2.0       # inches
TOLERANCE = 0.05  # inches: the measure starts at the font's descent
COUNT = 30
TOP, FOOT = 125, 675  # Quarto's default article page, in points

HEAD = "---\ntitle: Room\nformat: pdf\nfilters: [answer-space]\nanswer-space: 2in\n---\n"
WORD = re.compile(r'yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(Start|End)mark(\d+)x<')


def source() -> str:
    parts = [HEAD]
    for i in range(1, COUNT + 1):
        more = "More text for this exercise.\n\n" * (i % 4)
        parts.append(f"::: {{#exr-e{i}}}\nStartmark{i}x here.\n\n{more}Endmark{i}x\n:::\n")
    parts.append(f"Startmark{COUNT + 1}x\n")
    return "\n".join(parts)


def marks(html: str) -> dict:
    found = {}
    for page, text in enumerate(html.split("<page ")[1:]):
        for y_min, y_max, kind, number in WORD.findall(text):
            found[kind, int(number)] = (page, float(y_min), float(y_max))
    return found


def room(end, start) -> float:
    if end[0] == start[0]:
        return (start[1] - end[2]) / 72
    return (max(0, FOOT - end[2]) + max(0, start[1] - TOP)) / 72


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(ROOT / "_extensions", Path(tmp) / "_extensions")
        (Path(tmp) / "room.qmd").write_text(source())
        subprocess.run(["quarto", "render", "room.qmd"], cwd=tmp, check=True, capture_output=True)
        subprocess.run(["pdftotext", "-bbox", "room.pdf", "room.html"], cwd=tmp, check=True)
        found = marks((Path(tmp) / "room.html").read_text())
    rooms = [room(found["End", i], found["Start", i + 1]) for i in range(1, COUNT + 1)]
    short = [i + 1 for i, r in enumerate(rooms) if r < ASKED - TOLERANCE]
    print(f"least room after an exercise: {min(rooms):.2f}in of {ASKED}in")
    if short:
        print(f"too little room after exercises {short}")
    return 1 if short else 0


if __name__ == "__main__":
    sys.exit(main())
