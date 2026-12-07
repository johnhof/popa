import sys
from PIL import Image, ImageOps, ImageFilter
src, out = sys.argv[1], sys.argv[2]
g = Image.open(src).convert("L")
# Upscale 2x with smoothing so the line art stays crisp when shown large.
g = g.resize((g.width*2, g.height*2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
# Ink = dark. Alpha from inverted luminance with a contrast curve to kill JPEG grey.
a = ImageOps.invert(g).point(lambda v: 0 if v < 40 else 255 if v > 200 else int((v-40)*255/160))
def save(alpha, name):
    bbox = alpha.getbbox(); alpha = alpha.crop(bbox)
    im = Image.new("RGBA", alpha.size, (0,0,0,0)); im.putalpha(alpha)
    black = Image.new("RGBA", alpha.size, (0,0,0,255)); black.putalpha(alpha)
    black.save(f"{out}/{name}.png", optimize=True); print(name, alpha.size)
save(a, "crest")
# Shield only: crop the escutcheon (below the mantling/helm) and fill outside.
W,H = a.size
shield = a.crop((int(0.215*W), int(0.462*H), int(0.79*W), H))
save(shield, "shield")
# Knockout: white parts of the shield as alpha (for relief: raised field).
