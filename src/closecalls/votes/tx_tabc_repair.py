"""Make a cut-off PDF readable: keep the pages whose parts survived and build a new page list around them.

Common Crawl stores at most 1 MB of a file, and a PDF keeps its table of contents at the end, so ordinary readers refuse the
cut copies of the commission's scanned reports. The last page usually keeps its text layer and loses its picture.

    python -m closecalls.votes.tx_tabc_repair data/raw/tx_tabc/library/cut/AR1984.pdf AR1984_readable.pdf
"""
import re
import sys
import zlib
from pathlib import Path


def _inflate(data: bytes) -> bytes:
    d, out = zlib.decompressobj(), b""
    for i in range(0, len(data), 64):          # in small pieces, so that a damaged end costs only the end
        try:
            out += d.decompress(data[i:i + 64])
        except zlib.error:
            break
    return out


def _unpack(obj: bytes) -> bytes:
    """The content of an object stream: inflate it and undo the PNG row predictor if one was used."""
    start = re.search(rb"stream\r?\n", obj)
    head, data = obj[:start.start()], obj[start.end():obj.rfind(b"endstream")]
    data = _inflate(data) if b"FlateDecode" in head else data
    predictor = re.search(rb"/Predictor (\d+)", head)
    if not predictor or int(predictor[1]) < 10:
        return data
    width, out = int(re.search(rb"/Columns (\d+)", head)[1]), b""
    above = bytes(width)
    for i in range(0, len(data) - width, width + 1):
        row = bytearray(data[i + 1:i + 1 + width])
        if data[i] == 2:
            row = bytearray((a + b) & 255 for a, b in zip(row, above))
        above = bytes(row)
        out += above
    return out


def repair(raw: bytes) -> tuple[bytes, int]:
    """The readable PDF and its number of pages."""
    marks = [(int(m[1]), m.end()) for m in re.finditer(rb"(?<![\d.])(\d+) 0 obj\b", raw)]
    objects, place = {}, {}
    for (n, start), (_, stop) in zip(marks, marks[1:] + [(0, len(raw))]):
        end = raw.rfind(b"endobj", start, stop)
        if end >= 0:                                              # an object without an end is the one that was cut
            objects[n], place[n] = raw[start:end], start
    for n in [n for n, o in objects.items() if re.search(rb"/Type\s*/ObjStm", o)]:      # objects packed inside another
        o = objects.pop(n)
        content, first = _unpack(o), int(re.search(rb"/First (\d+)", o)[1])
        index = [int(x) for x in content[:first].split()]
        spots = index[1::2] + [len(content) - first]
        for i, inner in enumerate(index[::2]):
            objects[inner], place[inner] = content[first + spots[i]:first + spots[i + 1]], place[n] + i / 1e5
    pages = sorted((n for n, o in objects.items() if re.search(rb"/Type\s*/Page\b(?!s)", o)), key=place.get)
    for n in list(pages):                                         # fonts that were lost: any will do, the pages are pictures
        fonts = re.search(rb"/Font\s*<<(.*?)>>", objects[n], re.S)
        for f in re.findall(rb"/\S+?\s+(\d+) 0 R", fonts[1]) if fonts else []:
            objects.setdefault(int(f), b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>")
    root, tree = max(objects) + 1, max(objects) + 2
    for n in pages:
        objects[n] = re.sub(rb"/Parent \d+ 0 R", b"/Parent %d 0 R" % tree, objects[n])
    objects[root] = b"<</Type/Catalog/Pages %d 0 R>>" % tree
    objects[tree] = b"<</Type/Pages/Count %d/Kids[%s]>>" % (len(pages), b" ".join(b"%d 0 R" % n for n in pages))
    out, at = bytearray(b"%PDF-1.6\n"), {}
    for n in sorted(objects):
        at[n] = len(out)
        out += b"%d 0 obj\n" % n + objects[n].strip(b"\r\n") + b"\nendobj\n"
    table, size = len(out), tree + 1
    out += b"xref\n0 %d\n" % size
    out += b"".join(b"%010d %05d %s \n" % ((at[n], 0, b"n") if n in at else (0, 65535, b"f")) for n in range(size))
    out += b"trailer\n<</Size %d/Root %d 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (size, root, table)
    return bytes(out), len(pages)


if __name__ == "__main__":
    pdf, n = repair(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(pdf)
    print(n, "pages")
