import sys
from PIL import Image, ImageDraw, ImageChops
src, out = sys.argv[1], sys.argv[2]
a = Image.open(f"{out}/crest.png").getchannel("A")
W,H = a.size
L,T,R,B = [float(v) for v in sys.argv[3:7]]
s = a.crop((int(L*W), int(T*H), int(R*W), int(B*H)))
# Silhouette: threshold, then flood the outside from every edge pixel that is empty.
from PIL import ImageFilter
bw = s.point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(25))
fill = bw.convert("L").copy()
w,h = fill.size
for x in range(0,w,4):
    for y in (0,h-1):
        if fill.getpixel((x,y)) == 0: ImageDraw.floodfill(fill,(x,y),128)
for y in range(0,h,4):
    for x in (0,w-1):
        if fill.getpixel((x,y)) == 0: ImageDraw.floodfill(fill,(x,y),128)
outside = fill.point(lambda v: 255 if v == 128 else 0)
sil = ImageChops.invert(outside).filter(ImageFilter.MinFilter(25))
# Keep only the largest blob's inside: drop stray mantling slivers outside the outline.
s = ImageChops.multiply(s, sil)
for name, alpha in (("shield", s), ("shield-silhouette", sil)):
    bbox = sil.getbbox(); alpha = alpha.crop(bbox)
    im = Image.new("RGBA", alpha.size, (0,0,0,255)); im.putalpha(alpha); im.save(f"{out}/{name}.png", optimize=True)
    prev = Image.new("RGBA", alpha.size, (255,200,60,255)); prev.alpha_composite(im)
    prev.convert("RGB").resize((alpha.width//3, alpha.height//3)).save(f"/tmp/prev-{name}.png")
    print(name, alpha.size)
