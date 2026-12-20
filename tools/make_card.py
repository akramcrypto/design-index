import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1200, 630
BG = (11, 11, 12)
INK = (237, 234, 227)
GREY = (138, 138, 138)
DIM = (110, 110, 110)
ACCENT = (255, 74, 0)
RULE = (38, 38, 38)
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
SANS = os.path.join(FONTS, 'bric-800.ttf')
SANS_R = os.path.join(FONTS, 'bric-400.ttf')
MONO = os.path.join(FONTS, 'jb-500.ttf')

count = sys.argv[1] if len(sys.argv) > 1 else '9,060'
cats = sys.argv[2] if len(sys.argv) > 2 else '54'
out = sys.argv[3] if len(sys.argv) > 3 else 'og.png'

img = Image.new('RGB', (W, H), BG)

# warm glow, top right
glow = Image.new('RGB', (W, H), BG)
gd = ImageDraw.Draw(glow)
cx, cy, r = 1080, 40, 420
for i in range(r, 0, -4):
    a = int(26 * (1 - i / r) ** 2)
    gd.ellipse((cx - i, cy - i * 0.8, cx + i, cy + i * 0.8), fill=(BG[0] + a, BG[1] + int(a * 0.35), BG[2]))
glow = glow.filter(ImageFilter.GaussianBlur(40))
img = Image.blend(img, glow, 0.9)
d = ImageDraw.Draw(img)

def mono(size, tracking=2):
    f = ImageFont.truetype(MONO, size)
    return f

def draw_tracked(draw, xy, text, font, fill, tracking):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x

f_small = mono(15)
# header
x = draw_tracked(d, (68, 58), 'AKRAM', f_small, INK, 3)
x = draw_tracked(d, (x + 14, 58), '/', f_small, ACCENT, 3)
draw_tracked(d, (x + 14, 58), 'INDEX', f_small, (150, 150, 150), 3)

# headline
f_head = ImageFont.truetype(SANS, 96)
d.text((66, 221), '%s sites.' % count, font=f_head, fill=INK, anchor='ls')
d.text((66, 322), '%s categories.' % cats, font=f_head, fill=INK, anchor='ls')

# rule
d.line([(68, 358), (W - 68, 358)], fill=RULE, width=1)

# tagline
f_tag = ImageFont.truetype(SANS_R, 29)
tag1 = 'Stock photos, icons, type, code, AI tools. Every resource'
tag2 = 'worth opening, in one index.'
d.text((66, 400), tag1, font=f_tag, fill=GREY)
d.text((66, 438), tag2, font=f_tag, fill=GREY)

# footer row
f_foot = mono(14)
draw_tracked(d, (68, 556), 'SEARCH IN ONE KEYSTROKE', f_foot, DIM, 3)
tw = sum(d.textlength(c, font=f_foot) + 3 for c in 'DEC 2026') - 3
draw_tracked(d, (W - 68 - tw, 556), 'DEC 2026', f_foot, DIM, 3)

img.save(out, optimize=True)
print('saved', out, img.size)
