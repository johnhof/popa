"""Mirror the shared Google Photos albums in albums.json into the site.

albums.json holds two kinds of set:

- Rotating sets (heroes, projects): every album's photos are pooled into
  public/assets/photos/<set>/01.jpg ..., and the matching data-count in
  public/index.html is updated. These feed the landing page halves.
- Gallery sets ("kind": "gallery", e.g. woodworking): each album is one
  project, kept in public/assets/photos/<set>/<slug>/01.jpg ... and titled
  after the album. public/assets/photos/<set>.json lists the projects for the
  gallery page and the landing page. A gallery may be empty.

tools/photos.lock.json remembers which Google photo each file came from, and
which photos were deleted on purpose (flagged in the preview), so a sync never
brings those back.

Google offers no API for shared albums any more (since 2025-03-31), so this
reads the public share page. Every album is fetched before anything on disk
changes; if one fails or comes back empty, nothing is changed, because a change
on Google's side must never wipe the site.

Usage:
  python3 tools/sync_albums.py                     sync every set
  python3 tools/sync_albums.py add SET URL         register an album, then sync
  python3 tools/sync_albums.py remove SET URL      unregister an album, then sync
  python3 tools/sync_albums.py --offline           apply exclusions and renumber only
"""
import html as htmllib, io, json, pathlib, re, shutil, sys, urllib.request

from PIL import Image, ImageOps

from strip_metadata import strip
from blur_faces import process as blur_faces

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


def album(url):
    """(title, photo ids, taken) for a shared album: ids with its cover first,
    then album order; taken maps id -> when the photo was taken (ms), where the
    page says. Dates are only used to sort projects, never stored."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        page = r.read().decode("utf-8", "replace")
    keys = list(dict.fromkeys(re.findall(r"https://lh3\.googleusercontent\.com/pw/([A-Za-z0-9_-]+)", page)))
    if not keys:
        raise RuntimeError(f"no photos found at {url} (album unshared, or Google changed the page)")
    # The album's cover photo (the one Google shows for the link) always goes first.
    og = re.search(r'<meta property="og:image" content="https://lh3\.googleusercontent\.com/pw/([A-Za-z0-9_-]+)', page)
    if og and og.group(1) in keys:
        keys.remove(og.group(1))
        keys.insert(0, og.group(1))
    m = re.search(r"<title>(.*?)</title>", page, re.S)
    title = htmllib.unescape(m.group(1)).strip() if m else ""
    title = re.sub(r"\s*-\s*Google Photos$", "", title) or "Untitled"
    return title, keys, capture_times(page)


def capture_times(page):
    """id -> capture time (ms) from the page's data, where each photo's block
    ["https://lh3.../pw/<id>", width, height, ...] is followed by the time it
    was taken. The block's length varies, so walk its brackets to find its end."""
    taken = {}
    for m in re.finditer(r'\["https://lh3\.googleusercontent\.com/pw/([A-Za-z0-9_-]+)",\d', page):
        depth, i = 0, m.start()
        while i < len(page) and i < m.start() + 4000:
            c = page[i]
            if c == '"':
                i = page.index('"', i + 1)  # skip strings (ids contain no quotes)
            elif c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    t = re.match(r",(\d{12,13}),", page[i + 1:i + 20])
                    if t:
                        taken.setdefault(m.group(1), int(t.group(1)))
                    break
            i += 1
    return taken


def download(key, dest, source):  # source is kept for error messages only
    url = f"https://lh3.googleusercontent.com/pw/{key}=w2400-h2400"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(r.read()))).convert("RGB")
    im.thumbnail((LONG_EDGE, LONG_EDGE))
    im.save(dest, "JPEG", quality=78, optimize=True, progressive=True)
    # Nobody's face may be recognisable on the site.
    blur_faces(dest)
    # No location, date, camera or album link may leave with the photo.
    strip(dest)


def sync_folder(folder, sources, state, offline):
    """Make folder hold the wanted photos as 01.jpg ...; returns (count, added, dropped).

    sources maps photo id -> album url, in album order (ignored offline)."""
    folder.mkdir(parents=True, exist_ok=True)
    photos = state.setdefault("photos", {})      # id -> file name
    excluded = set(state.setdefault("excluded", []))

    if offline:
        wanted = [k for k in photos if k not in excluded and (folder / photos[k]).exists()]
    else:
        wanted = [k for k in sources if k not in excluded]

    # Follow the album's own order, so rearranging photos in Google Photos
    # rearranges them on the site. (Offline, the existing order stands.)
    order = list(wanted)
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
    return len(order), len(added), len(dropped)


def slugify(title, taken):
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "project"
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    return slug


def sync_rotating(name, entry, fetched, state, offline):
    sources = {}
    for url in entry["albums"]:
        for k in fetched.get(url, ("", [], {}))[1]:
            sources.setdefault(k, url)
    count, added, dropped = sync_folder(PHOTOS / name, sources, state, offline)
    if not count:
        raise RuntimeError(f"set {name}: no photos left")
    page = PAGE.read_text()
    new = re.sub(rf'(data-photos="/assets/photos/{re.escape(name)}/" data-count=")\d+(")', rf"\g<1>{count}\2", page)
    if new != page:
        PAGE.write_text(new)
    print(f"{name}: {count} photos (+{added} new, -{dropped} removed)")


def sync_gallery(name, entry, fetched, state, offline):
    projects = state.setdefault("projects", {})   # album url -> {slug, title, photos, excluded}
    root = PHOTOS / name
    root.mkdir(parents=True, exist_ok=True)

    # Albums no longer registered lose their folder.
    for url in [u for u in projects if u not in entry["albums"]]:
        shutil.rmtree(root / projects.pop(url)["slug"], ignore_errors=True)

    manifest = []
    for url in entry["albums"]:
        p = projects.get(url)
        if p is None and offline:
            continue  # never synced yet: needs a fetch for its title and photos
        if p is None:
            title = re.sub(rf"^{re.escape(name)}\s*/\s*", "", fetched[url][0], flags=re.I) or fetched[url][0]
            p = projects[url] = {"slug": slugify(title, {q["slug"] for q in projects.values()})}
        if not offline:
            # "Woodworking / Noah's ark" is just "Noah's ark" inside the woodworking gallery.
            p["title"] = re.sub(rf"^{re.escape(name)}\s*/\s*", "", fetched[url][0], flags=re.I) or fetched[url][0]
        sources = {} if offline else {k: url for k in fetched[url][1]}
        count, added, dropped = sync_folder(root / p["slug"], sources, p, offline)
        print(f"{name}/{p['slug']}: {count} photos (+{added} new, -{dropped} removed)")
        if count:
            dates = fetched.get(url, ("", [], {}))[2]
            manifest.append({
                "slug": p["slug"],
                "title": p["title"],
                "photos": [f"/assets/photos/{name}/{p['slug']}/{n:02d}.jpg" for n in range(1, count + 1)],
                "_latest": max((dates.get(k, 0) for k in p["photos"]), default=0),
            })
    # Newest first: by the date of each project's most recent photo, falling back
    # to the order albums were added when dates are missing (e.g. offline).
    # Only the order is kept; the dates themselves never reach the site.
    manifest.reverse()
    if all(m["_latest"] for m in manifest):
        manifest.sort(key=lambda m: m["_latest"], reverse=True)
    elif offline:
        previous = [m["slug"] for m in load(PHOTOS / f"{name}.json", [])]
        manifest.sort(key=lambda m: previous.index(m["slug"]) if m["slug"] in previous else -1)
    for m in manifest:
        del m["_latest"]
    save(PHOTOS / f"{name}.json", manifest)
    print(f"{name}: {len(manifest)} projects")


def main(argv):
    offline = "--offline" in argv
    args = [a for a in argv if not a.startswith("--")]
    registry = load(REGISTRY, {})
    lock = load(LOCK, {})

    if args and args[0] in ("add", "remove"):
        if len(args) != 3:
            sys.exit(f"usage: {args[0]} SET URL")
        verb, name, url = args
        if name not in registry:
            sys.exit(f"no set named {name}; sets are {', '.join(registry)}")
        entry = registry[name]
        albums = entry["albums"]
        if verb == "add":
            album(url)  # refuse links that do not resolve to photos
            if url not in albums:
                albums.append(url)
        elif url in albums:
            albums.remove(url)
        else:
            sys.exit(f"{url} is not registered under {name}")
        if not albums and entry.get("kind") != "gallery":
            sys.exit(f"refusing to leave set {name} with no albums")

    # Fetch every album before touching anything on disk.
    fetched = {}
    if not offline:
        for entry in registry.values():
            for url in entry["albums"]:
                if url not in fetched:
                    fetched[url] = album(url)

    for name, entry in registry.items():
        sync = sync_gallery if entry.get("kind") == "gallery" else sync_rotating
        sync(name, entry, fetched, lock.setdefault(name, {}), offline)

    save(REGISTRY, registry)
    save(LOCK, lock)


if __name__ == "__main__":
    main(sys.argv[1:])
