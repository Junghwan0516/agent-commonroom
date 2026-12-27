"""Generate original code-drawn app icons. Pillow is a build-only dependency."""
from pathlib import Path
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]
for name,size in [('icon-192.png',192),('icon-512.png',512),('icon-maskable-512.png',512),('apple-touch-icon.png',180)]:
    image=Image.new('RGB',(size,size),'#193e34')
    d=ImageDraw.Draw(image)
    # Thick open ring forms a simple c within the maskable safe zone.
    box=(int(size*.26),int(size*.26),int(size*.74),int(size*.74))
    d.arc(box,45,315,fill='#d4f482',width=int(size*.095))
    image.save(ROOT/'web'/name)
