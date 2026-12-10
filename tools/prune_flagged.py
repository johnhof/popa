"""Delete the photos flagged in the preview, then renumber what is left.

Rotating heroes read a numbered set (01.jpg ... NN.jpg) and a data-count, so
after deleting, each affected folder is renumbered without gaps and every page
pointing at it gets the new count. Clears tools/flagged.txt when done.

Usage: python3 tools/prune_flagged.py [--dry-run]
"""
import pathlib, re, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent / "public"
FLAGS = TOOLS / "flagged.txt"
dry = "--dry-run" in sys.argv

flags = [l.strip() for l in FLAGS.read_text().splitlines() if l.strip()] if FLAGS.exists() else []
if not flags:
    sys.exit("nothing flagged")

folders = set()
for f in flags:
    file = ROOT / f.lstrip("/")
    print(("would delete " if dry else "delete ") + f)
    if not dry and file.exists():
        file.unlink()
    folders.add(file.parent)

for folder in sorted(folders):
    gone = {ROOT / f.lstrip("/") for f in flags}
    left = sorted(p for p in folder.glob("*.jpg") if re.fullmatch(r"\d+\.jpg", p.name) and p not in gone)
    rel = "assets/" + folder.relative_to(ROOT / "directions" / "assets").as_posix() + "/"
    print(f"{folder.relative_to(ROOT)}: {len(left)} photos remain")
    if dry:
        continue
    # Two passes so renames never collide.
    tmp = [p.rename(p.with_name(f"_tmp{i}.jpg")) for i, p in enumerate(left)]
    for i, p in enumerate(tmp, 1):
        p.rename(folder / f"{i:02d}.jpg")
    for page in ROOT.rglob("*.html"):
        html = page.read_text()
        new = re.sub(rf'(data-photos="{re.escape(rel)}" data-count=")\d+(")', rf"\g<1>{len(left)}\2", html)
        if new != html:
            page.write_text(new)
            print(f"  {page.relative_to(ROOT)}: data-count={len(left)}")

if not dry:
    FLAGS.write_text("")
