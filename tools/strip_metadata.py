"""Remove everything from JPEGs except what is needed to show the picture.

Photos on the site must not reveal where or when they were taken, or which
album they came from. This rewrites each file's header segments without
re-encoding the image: it keeps JFIF and the image data, drops every other
APPn segment (EXIF, GPS, XMP, IPTC, ICC, maker notes) and every comment, and
adds one neutral comment so the file still says what it is.

tools/sync_albums.py runs this on every photo it downloads.

Usage: python3 tools/strip_metadata.py [FILE_OR_DIR ...]   (default: public/)
"""
import pathlib, struct, sys

COMMENT = b"John Hofrichter's own photograph."
KEEP_APP = {0xE0}          # APP0 (JFIF) only
DROP = {0xFE}              # COM


def strip(path):
    """Rewrite path in place; returns the names of the segments removed."""
    data = path.read_bytes()
    if data[:2] != b"\xff\xd8":
        raise ValueError(f"{path} is not a JPEG")
    out, removed, i = bytearray(b"\xff\xd8"), [], 2
    while i < len(data):
        if data[i] != 0xFF:
            raise ValueError(f"{path}: bad segment at byte {i}")
        marker = data[i + 1]
        if marker == 0xDA:  # start of scan: the image data follows, keep the rest as is
            out += COMMENT_SEGMENT + data[i:]
            break
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        segment = data[i:i + 2 + length]
        if (0xE0 <= marker <= 0xEF and marker not in KEEP_APP) or marker in DROP:
            removed.append(f"APP{marker - 0xE0}" if marker != 0xFE else "COM")
        else:
            out += segment
        i += 2 + length
    path.write_bytes(bytes(out))
    return removed


COMMENT_SEGMENT = b"\xff\xfe" + struct.pack(">H", len(COMMENT) + 2) + COMMENT


def main(args):
    targets = [pathlib.Path(a) for a in args] or [pathlib.Path(__file__).resolve().parent.parent / "public"]
    files = [f for t in targets for f in ([t] if t.is_file() else sorted(t.rglob("*.jp*g")))]
    tally = {}
    for f in files:
        for name in strip(f):
            tally[name] = tally.get(name, 0) + 1
    print(f"{len(files)} photos cleaned; removed: {tally or 'nothing'}")


if __name__ == "__main__":
    main(sys.argv[1:])
