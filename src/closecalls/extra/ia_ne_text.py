"""Text of the Iowa and Nebraska PDFs, page by page: the text in the file where there is some, else read from the picture with tesseract.

The result is kept beside the PDFs in a folder named "text", so each picture is read once. A page that came from a picture starts with the
mark PICTURE, because letters and figures read that way can be wrong: such votes are checked against the page itself (see the modules).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

PICTURE = "[read from a picture]"
FEWEST_WORDS = 12                                           # a page with fewer words is taken for a picture


def _run(*cmd: str) -> str:
    env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
    return subprocess.run(cmd, capture_output=True, env=env, timeout=600).stdout.decode("utf8", "replace")


def page_count(pdf: Path) -> int:
    for line in _run("pdfinfo", str(pdf)).splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    return 0


def picture(pdf: Path, page: int, out: Path, dpi: int = 200) -> Path:
    """One page as a grey picture"""
    _run("pdftoppm", "-r", str(dpi), "-gray", "-f", str(page), "-l", str(page), "-png", "-singlefile", str(pdf), str(out.with_suffix("")))
    return out.with_suffix(".png")


def read_picture(pdf: Path, page: int, dpi: int = 200, layout: int = 6) -> str:
    with tempfile.TemporaryDirectory() as d:
        png = picture(pdf, page, Path(d) / "p", dpi)
        if not png.exists():
            return ""
        return _run("tesseract", str(png), "-", "--psm", str(layout), "-c", "preserve_interword_spaces=1")


def pages(pdf: Path, most: int = 40) -> list[str]:
    """The pages of a PDF as text. Pictures beyond page `most` are not read."""
    pdf = Path(pdf)
    cache = pdf.parent / "text" / (pdf.name + ".txt")
    if cache.exists():
        return cache.read_text(encoding="utf8").split("\f")
    n = page_count(pdf)
    out = _run("pdftotext", "-layout", str(pdf), "-").split("\f")[:n]
    out += [""] * (n - len(out))
    for i, t in enumerate(out):
        if len(t.split()) < FEWEST_WORDS and i < most:
            out[i] = PICTURE + "\n" + read_picture(pdf, i + 1)
    out = [t.replace("\f", " ") for t in out]
    cache.parent.mkdir(exist_ok=True)
    cache.write_text("\f".join(out), encoding="utf8")
    return out
