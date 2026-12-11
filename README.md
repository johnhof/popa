johnhofrichter.com
==================

John Hofrichter's personal site, served by Firebase Hosting (project
`popa-40225`). Everything in `public/` is the site; nothing is built.

| Page | File | What it is |
|---|---|---|
| `/` | `public/index.html` | Charcoal and yellow halves with the family crest on the seam. Hovering a half (tapping on a phone) shows its photo and links: profiles on the left, woodworking projects on the right. |
| `/woodworking/` | `public/woodworking/index.html` | The projects listed on the left; on the right, a column of covers, or a selected project's photos. |

Photos
------

Every photo comes from a **shared Google Photos album**. `albums.json` lists
which albums feed which part of the site:

| Set | Where it shows | How albums are used |
|---|---|---|
| `woodworking` | The woodworking gallery, and the newest projects under Woodworking on the landing page | **One album per project.** The album's name is the project title; a leading `Woodworking /` is dropped. |
| `heroes` | Landing page, left (profiles) half | All albums pooled; a random photo each time the half opens. |
| `projects` | Landing page, right (woodworking) half | Same as `heroes`. |

### Add a project (or any album)

1. In Google Photos, share the album and copy its link.
2. On GitHub: **Actions → Sync photo albums → Run workflow**.
3. Choose **add album**, pick the set (`woodworking` for a new project), paste
   the link, and run it.

The job downloads the photos, commits them to `master` and deploys the site.
Projects are ordered by their most recent photo (when it was taken), newest
first. The dates are read from Google only to sort; they are never stored.

From a checkout instead (needs `pip install -r tools/requirements.txt`):
`python3 tools/sync_albums.py add woodworking <link>`, then commit and push.

### Remove an album

Same workflow, choose **remove album**, pick the set and paste the same link.
The album's photos leave the site. (`heroes` and `projects` must keep at least
one album.)

### Change an album's photos

Just edit the album in Google Photos. The **weekly sync** (Mondays) picks up
photos added to or removed from every registered album, and follows each
album's order, so drag photos into place in Google Photos to reorder them.
A project's cover on the site is always its album's cover photo, shown first. To pick changes up
now, run the workflow with **sync**.

Renaming an album renames the project on the next sync.

### Delete individual photos for good

Removing a photo from its album is enough. To drop one from the site but keep
it in the album:

1. Run the preview server (below) and open the page.
2. Open the half or project and click the **X** in its corner on each photo
   to drop. Click again to undo. (Landing page photos only, for now.)
3. Run `python3 tools/prune_flagged.py`, then commit and push.

Pruned photos are recorded in `tools/photos.lock.json` and never come back,
whatever later syncs see.

### Privacy

- Every photo is stripped of EXIF, GPS, dates, camera details and comments
  as it is downloaded (`tools/strip_metadata.py`). Nothing on the site says
  where or when a photo was taken.
- Every face is blurred as photos are downloaded (`tools/blur_faces.py`, using
  OpenCV's YuNet detector), John's included: it finds faces but not whose. It
  can miss faces in profile or far away, so check new albums on the preview;
  a missed face can be dropped with the flag X.
- `albums.json` holds the shared album links. Anyone with a shared album link
  can open the album in Google Photos, which may show dates and, unless the
  album's **Hide photo location data** option is on, locations. While this
  repository is public, keep that option on for every registered album.

### If a sync fails

The sync reads Google's public share pages (Google has no API for shared
albums any more). If an album can't be read or comes back empty, the sync
stops **without changing anything**, so the live site is never emptied. The
failed run in the Actions tab says which album; usually it has been unshared.

Previewing
----------

```
python3 tools/serve.py          # http://<this machine>:8765/
```

Serves `public/` to the local network without caching, and adds the photo
flagging X. That tool exists only on the preview server, never on the site.

Deploying
---------

Pushes deploy automatically (`.github/workflows/`):

- **`master`** deploys the live site.
- **Any other branch** deploys to its own preview address, named after the
  branch, e.g. `popa-40225--crest-redesign-<hash>.web.app`. The address is in
  that run's summary, as a "Preview ready" notice on the commit, and under
  **Deployments** on the repo page (and "View deployment" on its pull request).
  It stays the same for every push, and lasts 30 days from the last push.

Both use the `FIREBASE_SERVICE_ACCOUNT_POPA_40225` repository secret, a
Firebase service-account key. The account needs the Firebase Hosting Admin,
Firebase Viewer, API Keys Viewer and Firebase Authentication Admin roles, and
the project needs the Cloud Resource Manager and Firebase Hosting APIs enabled.

Other files
-----------

| Path | Purpose |
|---|---|
| `PRODUCT.md` | What the site is for, and decisions worth keeping. |
| `tools/photos.lock.json` | Which Google photo each file came from, and which were deleted on purpose. Written by the tools; don't edit by hand. |
| `tools/crest/` | The crest's source image and the scripts that cut it out. |
| `tools/models/` | The YuNet face-detection model (OpenCV model zoo, MIT licence). |
| `public/assets/site.css` | Palette (the yellow is set in OKLCH) and shared basics. |
