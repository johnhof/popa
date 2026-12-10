# Photos

All photos are John's own, mirrored from shared Google Photos albums.

- `albums.json` (repo root) lists the albums behind each set: `heroes`
  (profiles, left half) and `projects` (woodworking, right half).
- `tools/sync_albums.py` downloads, sizes and numbers them; the "Sync photo
  albums" GitHub workflow runs it weekly, and its Run workflow button adds or
  removes an album.
- `tools/photos.lock.json` maps each file to its Google photo, and lists photos
  deleted on purpose so syncs never restore them. Flag photos in the preview
  (`tools/serve.py`) and run `tools/prune_flagged.py` to delete them.
