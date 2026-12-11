"""Blur every face in the site's photos.

Uses YuNet (tools/models/face_detection_yunet_2023mar.onnx, from OpenCV's
model zoo, MIT licence) to find faces, then blurs each one under a soft-edged
oval a little larger than the face, so nobody in a photo can be recognised.
That includes John: the detector finds faces, it doesn't know whose they are.

A file is only rewritten when a face is found, so running this again over
photos that are already blurred changes nothing. tools/sync_albums.py runs it
on every photo it downloads.

Needs opencv-python-headless and numpy.

Usage:
  python3 tools/blur_faces.py [--dry-run] [FILE_OR_DIR ...]   (default: public/)
"""
import pathlib, sys

import cv2
import numpy as np

MODEL = pathlib.Path(__file__).resolve().parent / "models" / "face_detection_yunet_2023mar.onnx"
SCORE = 0.85         # detector confidence needed to count as a face
GROW = 1.6           # blur an area this much larger than the detected box
BLOCKS = 5           # pixelate the face to about this many blocks across

_detector = None


def faces(image):
    """Face boxes (x, y, w, h) in an OpenCV BGR image."""
    global _detector
    h, w = image.shape[:2]
    if _detector is None:
        _detector = cv2.FaceDetectorYN.create(str(MODEL), "", (w, h), SCORE, 0.3, 5000)
    _detector.setInputSize((w, h))
    _, found = _detector.detect(image)
    return [] if found is None else [tuple(int(v) for v in f[:4]) for f in found]


def blur(image, boxes):
    """Return a copy of image with each box blurred under a feathered oval."""
    out = image.copy()
    h, w = image.shape[:2]
    for x, y, bw, bh in boxes:
        cx, cy = x + bw / 2, y + bh / 2
        rx, ry = bw * GROW / 2, bh * GROW / 2
        x0, y0 = max(0, int(cx - rx * 1.2)), max(0, int(cy - ry * 1.2))
        x1, y1 = min(w, int(cx + rx * 1.2)), min(h, int(cy + ry * 1.2))
        if x1 <= x0 or y1 <= y0:
            continue
        region = out[y0:y1, x0:x1]
        # Heavy blur: pixelate coarsely, then smooth twice, so no feature survives.
        across = max(1, BLOCKS)
        down = max(1, round(across * (y1 - y0) / (x1 - x0)))
        small = cv2.resize(region, (across, down), interpolation=cv2.INTER_AREA)
        k = max(3, ((x1 - x0) // 3) | 1)
        hidden = cv2.resize(small, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
        hidden = cv2.GaussianBlur(cv2.GaussianBlur(hidden, (k, k), 0), (k, k), 0)
        mask = np.zeros((y1 - y0, x1 - x0), np.float32)
        cv2.ellipse(mask, (int(cx - x0), int(cy - y0)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
        f = max(3, (int(min(rx, ry) * 0.25)) | 1)
        mask = cv2.GaussianBlur(mask, (f, f), 0)[..., None]
        out[y0:y1, x0:x1] = (hidden * mask + region * (1 - mask)).astype(np.uint8)
    return out


def process(path, dry_run=False):
    """Blur faces in a JPEG in place; returns how many faces were found."""
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"can't read {path}")
    boxes = faces(image)
    if boxes and not dry_run:
        ok, data = cv2.imencode(".jpg", blur(image, boxes), [cv2.IMWRITE_JPEG_QUALITY, 82, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
        if not ok:
            raise ValueError(f"can't write {path}")
        path.write_bytes(data.tobytes())
        from strip_metadata import strip
        strip(path)
    return len(boxes)


def main(args):
    dry = "--dry-run" in args
    targets = [pathlib.Path(a) for a in args if not a.startswith("--")] or [MODEL.parent.parent.parent / "public"]
    files = [f for t in targets for f in ([t] if t.is_file() else sorted(t.rglob("*.jp*g")))]
    total = 0
    for f in files:
        n = process(f, dry)
        if n:
            total += n
            print(f"{'would blur' if dry else 'blurred'} {n} face{'s' if n > 1 else ''}: {f}")
    print(f"{len(files)} photos checked, {total} faces {'found' if dry else 'blurred'}")


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    main(sys.argv[1:])
