"""Delete the photos flagged in the preview, for good.

Each flagged file's Google photo id is added to the set's exclusions in
tools/photos.lock.json, so album syncs never bring it back; then the set is
renumbered offline by tools/sync_albums.py. Clears tools/flagged.txt when done.

Usage: python3 tools/prune_flagged.py [--dry-run]
"""
import json, pathlib, subprocess, sys

TOOLS = pathlib.Path(__file__).resolve().parent
FLAGS = TOOLS / "flagged.txt"
LOCK = TOOLS / "photos.lock.json"
dry = "--dry-run" in sys.argv

flags = [l.strip() for l in FLAGS.read_text().splitlines() if l.strip()] if FLAGS.exists() else []
if not flags:
    sys.exit("nothing flagged")

lock = json.loads(LOCK.read_text())
for path in flags:
    # /assets/photos/<set>/NN.jpg, or /assets/photos/<set>/<project>/NN.jpg for galleries
    parts = path.strip("/").split("/")[2:]
    file = parts[-1]
    state = lock.get(parts[0], {})
    if len(parts) == 3:
        state = next((p for p in state.get("projects", {}).values() if p["slug"] == parts[1]), {})
    key = next((k for k, f in state.get("photos", {}).items() if f == file), None)
    if key is None:
        sys.exit(f"{path} is not in tools/photos.lock.json; run tools/sync_albums.py first")
    print(("would exclude " if dry else "exclude ") + f"{path} ({key[:12]}…)")
    if key not in state["excluded"]:
        state["excluded"].append(key)

if dry:
    sys.exit(0)
LOCK.write_text(json.dumps(lock, indent=2) + "\n")
subprocess.run([sys.executable, str(TOOLS / "sync_albums.py"), "--offline"], check=True)
FLAGS.write_text("")
