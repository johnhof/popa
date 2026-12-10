"""Mirror the shared Google Photos albums in albums.json into the site.

Each set in albums.json (heroes, projects, ...) lists shared-album links. A sync
fetches every album, downloads photos it has not seen, drops photos that left
their album, renumbers the set as public/assets/photos/<set>/01.jpg ... and
updates the matching data-count in public/index.html.

tools/photos.lock.json remembers which Google photo each file came from, and
which photos were deleted on purpose (flagged in the preview), so a sync never
brings those back.

Google offers no API for shared albums any more (since 2025-03-31), so this
reads the public share page. If any album fails or comes back empty, nothing is
changed: a change on Google's side must never wipe the site.

Usage:
  python3 tools/sync_albums.py                     sync every set
  python3 tools/sync_albums.py add SET URL         register an album, then sync
  python3 tools/sync_albums.py remove SET URL      unregister an album, then sync
  python3 tools/sync_albums.py --offline           apply exclusions and renumber only
"""
import io, json, pathlib, re, sys, urllib.request

from PIL import Image, ImageOps

REPO = pathlib.Path(__file__).resolve().parent.parent
REGISTRY = REPO / "albums.json"
LOCK = REPO / "tools" / "photos.lock.json"
PHOTOS = REPO / "public" / "assets" / "photos"
PAGE = REPO / "public" / "index.html"
UA = {"User-Agent": "Mozilla/5.0 (johnhofrichter.com album sync)"}
LONG_EDGE = 1800


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def album_keys(url):
    """Photo ids in a shared album, in album order."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        html = r.read().decode("utf-8", "replace")
    keys = list(dict.fromkeys(re.findall(r"https://lh3\.googleusercontent\.com/pw/([A-Za-z0-9_-]+)", html)))
    if not keys:
        raise RuntimeError(f"no photos found at {url} (album unshared, or Google changed the page)")
    return keys


def download(key, dest, source):
    url = f"https://lh3.googleusercontent.com/pw/{key}=w2400-h2400"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(r.read()))).convert("RGB")
    im.thumbnail((LONG_EDGE, LONG_EDGE))
    comment = f"John Hofrichter's own photograph, from the shared album {source}; resized, not generated."
    im.save(dest, quality=78, optimize=True, progressive=True, comment=comment.encode())


def sync_set(name, urls, state, offline):
    folder = PHOTOS / name
    folder.mkdir(parents=True, exist_ok=True)
    photos = state.setdefault("photos", {})      # key -> file name
    excluded = set(state.setdefault("excluded", []))

    if offline:
        wanted = [k for k in photos if k not in excluded and (folder / photos[k]).exists()]
        sources = {}
    else:
        wanted, sources = [], {}
        for url in urls:
            for k in album_keys(url):
                sources.setdefault(k, url)
                if k not in wanted and k not in excluded:
                    wanted.append(k)
        if not wanted:
            raise RuntimeError(f"set {name}: every album is empty")

    # Keep the existing order, then append new photos in album order.
    order = [k for k in photos if k in wanted] + [k for k in wanted if k not in photos]
    added = [k for k in order if k not in photos or not (folder / photos[k]).exists()]
    dropped = [k for k in photos if k not in wanted]

    # Download first: if Google fails midway, nothing on disk has moved yet.
    staged = {}
    try:
        for i, k in enumerate(added):
            staged[k] = folder / f"_new{i}.jpg"
            download(k, staged[k], sources[k])
    except Exception:
        for f in staged.values():
            f.unlink(missing_ok=True)
        raise
    # Then stage existing files under temporary names so renumbering never collides.
    for i, k in enumerate(order):
        if k not in staged:
            staged[k] = folder / f"_old{i}.jpg"
            (folder / photos[k]).rename(staged[k])
    for k in dropped:
        (folder / photos[k]).unlink(missing_ok=True)

    state["photos"] = {}
    for n, k in enumerate(order, 1):
        staged[k].rename(folder / f"{n:02d}.jpg")
        state["photos"][k] = f"{n:02d}.jpg"
    state["excluded"] = sorted(excluded)

    html = PAGE.read_text()
    new = re.sub(rf'(data-photos="/assets/photos/{re.escape(name)}/" data-count=")\d+(")', rf"\g<1>{len(order)}\2", html)
    if new != html:
        PAGE.write_text(new)
    print(f"{name}: {len(order)} photos (+{len(added)} new, -{len(dropped)} removed)")


def main(argv):
    offline = "--offline" in argv
    args = [a for a in argv if not a.startswith("--")]
    registry = load(REGISTRY, {})
    lock = load(LOCK, {})

    if args and args[0] in ("add", "remove"):
        if len(args) != 3:
            sys.exit(f"usage: {args[0]} SET URL")
        verb, name, url = args
        albums = registry.setdefault(name, {"albums": []})["albums"]
        if verb == "add":
            album_keys(url)  # refuse links that do not resolve to photos
            if url not in albums:
                albums.append(url)
        elif url in albums:
            albums.remove(url)
        else:
            sys.exit(f"{url} is not registered under {name}")
        if not albums:
            sys.exit(f"refusing to leave set {name} with no albums")

    for name, entry in registry.items():
        sync_set(name, entry["albums"], lock.setdefault(name, {}), offline)

    save(REGISTRY, registry)
    save(LOCK, lock)


if __name__ == "__main__":
    main(sys.argv[1:])
