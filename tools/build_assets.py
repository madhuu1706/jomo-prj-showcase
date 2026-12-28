"""Convert client photos to WebP (thumb 600w + full 1800w) and write assets/manifest.json.
Usage: python tools/build_assets.py   (reads ../<client>/ folders, writes public_html/assets)"""
import os, re, json, sys
from PIL import Image, ImageOps, ImageFilter
try:
    from pillow_heif import register_heif_opener; register_heif_opener()
except Exception: pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'public_html', 'assets')
EXT = {'.jpg', '.jpeg', '.png', '.heic'}

# Photos saved sideways without EXIF info: degrees counter-clockwise to turn them upright.
# Mrs. Poornima: hand-picked photos from poornima/Raw Photo (2 per area); sideways ones turned upright.
SRCDIR = {'poornima': os.path.join('poornima', 'Raw Photo')}
SELECT = {'poornima': ['183A0001.JPG', '183A0024.JPG', '183A0039.JPG', '183A0050.JPG', '183A0097.JPG',
                       '183A0090.JPG', '183A0114.JPG', '183A0149.JPG', '183A0137.JPG', '183A0146.JPG']}
SLUG = {'Mrs.Asha Narayan': 'Asha Narayan', 'KrishnaPriya': 'poornima', 'poornima': 'mrs-poornima'}
# client page order on the site (anything not listed goes last, alphabetical)
ORDER = ['pooja', 'anitha', 'asha-ravichandran', 'asha-narayan', 'suraj', 'priya-meghanathan', 'preethi-illam', 'mrs-poornima', 'yogeshwari', 'ramakrishnan', 'mohan', 'sunil', 'poornima']
# Vimeo videos per client id (tools/videos.json), copied into the manifest
VIDEOS = json.load(open(os.path.join(ROOT, 'tools', 'videos.json'), encoding='utf-8'))
ROTATE = {('poornima', f): 90 for f in ('183A0090.JPG', '183A0149.JPG', '183A0146.JPG')}
ROTATE.update({('Mohan', f): 90 for f in ('183A0156.JPG','183A0158.JPG','183A0160.JPG','183A0210.JPG','183A0221.JPG','183A0230.JPG')})

# Display title (Mr./Mrs.) and builder per client. Folder name stays the client name; label = title + name.
# builder -> logos/builders/<id>.svg with its width/height (for layout). None = individual house.
BUILDERS = {'jomo': (400, 135, 'png'), 'casagrand': (400, 135, 'png'), 'silversky': (400, 135, 'png'), 'brigade': (400, 135, 'png'), 'ayana': (316, 169, 'svg'), 'florence': (130, 58, 'png')}
META = {
    'Pooja': ('Mrs.', 'brigade'),
    'Mohan': ('Mr.', 'jomo'), 'Suraj': ('Mr.', 'silversky'), 'Preethi Illam': ('', 'jomo'),
    'KrishnaPriya': ('Mrs.', 'brigade'), 'poornima': ('Mrs.', 'brigade'), 'Yogeshwari': ('Mrs.', 'brigade'), 'Ramakrishnan': ('Mr.', 'brigade'),
    'Priya Meghanathan': ('Mrs.', 'ayana'), 'Sunil': ('Mr.', 'jomo'),
    'Mrs.Asha Narayan': ('Mrs.', 'florence'),
}
COVER = {'Pooja': 'l1 (3).HEIC', 'Mrs.Asha Narayan': 'L1.png', 'poornima': '183A0114.JPG'}   # tile cover when it should not be the first photo (gallery order is unchanged)
DISPLAY = {'Mrs.Asha Narayan': 'Asha Narayan', 'poornima': 'Poornima'}   # shown name when it differs from the folder name

# Photos hidden from these client galleries (owner picked which ones to show). Names are the output names.
DROP = {
    'mohan': '183a0163 183a0164 183a0165 183a0166 183a0171 183a0177 183a0182 183a0185 183a0201 183a0202 183a0207 183a0209 183a0221 183a0230 183a0235 183a0238 183a0240'.split(),
    'suraj': 'jomo-editedphotos-hires-3 jomo-editedphotos-hires-4 jomo-editedphotos-hires-5 jomo-editedphotos-hires-6 jomo-editedphotos-hires-8 jomo-editedphotos-hires-9 jomo-editedphotos-hires-10 jomo-editedphotos-hires-15 jomo-editedphotos-hires-17 jomo-editedphotos-hires-18 jomo-editedphotos-hires-19 jomo-editedphotos-hires-20 jomo-editedphotos-hires-21 jomo-editedphotos-hires-22 jomo-editedphotos-hires-23 jomo-editedphotos-hires-24 jomo-editedphotos-hires-25 jomo-editedphotos-hires-26 jomo-editedphotos-hires-27 jomo-editedphotos-hires-28 jomo-editedphotos-hires-29 jomo-editedphotos-hires-31 jomo-editedphotos-hires-32 jomo-editedphotos-hires-34 jomo-editedphotos-hires-36 jomo-editedphotos-hires-39 jomo-editedphotos-hires-42 jomo-editedphotos-hires-43 jomo-editedphotos-hires-44 jomo-editedphotos-hires-45 jomo-editedphotos-hires-46 jomo-editedphotos-hires-47 jomo-editedphotos-hires-48 jomo-editedphotos-hires-49 jomo-editedphotos-hires-50 jomo-editedphotos-hires-51 jomo-editedphotos-hires-52 jomo-editedphotos-hires-53 jomo-editedphotos-hires-54 jomo-editedphotos-hires-55 jomo-editedphotos-hires-56 jomo-editedphotos-hires-58 jomo-editedphotos-hires-59 jomo-editedphotos-hires-61 jomo-editedphotos-hires-63 jomo-editedphotos-hires-66 jomo-editedphotos-hires-68 jomo-editedphotos-hires-70 jomo-editedphotos-hires-72 jomo-editedphotos-hires-74 jomo-editedphotos-hires-79 jomo-editedphotos-hires-80 jomo-editedphotos-hires-81 jomo-editedphotos-hires-82 jomo-editedphotos-hires-86 jomo-editedphotos-hires-87 jomo-editedphotos-hires-88 jomo-editedphotos-hires-90 jomo-editedphotos-hires-92 jomo-editedphotos-hires-94 jomo-editedphotos-hires-95 jomo-editedphotos-hires-97 jomo-editedphotos-hires-98 jomo-editedphotos-hires-99 jomo-editedphotos-hires-100 jomo-editedphotos-hires-101 jomo-editedphotos-hires-102 jomo-editedphotos-hires-103 jomo-editedphotos-hires-105 jomo-editedphotos-hires-107 jomo-editedphotos-hires-108 jomo-editedphotos-hires-110 jomo-editedphotos-hires-111 jomo-editedphotos-hires-114 jomo-editedphotos-hires-115 jomo-editedphotos-hires-116 jomo-editedphotos-hires-119 jomo-editedphotos-hires-120 jomo-editedphotos-hires-123 jomo-editedphotos-hires-124 jomo-editedphotos-hires-125 jomo-editedphotos-hires-126 jomo-editedphotos-hires-127 jomo-editedphotos-hires-128 jomo-editedphotos-hires-129 jomo-editedphotos-hires-130 jomo-editedphotos-hires-131 jomo-editedphotos-hires-132 jomo-editedphotos-hires-133 jomo-editedphotos-hires-136 jomo-editedphotos-hires-137 jomo-editedphotos-hires'.split(),
}

def nat(s): return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]
def slug(s): return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', s.lower())).strip('-')

LOGO = Image.open(os.path.join(ROOT, 'logos', 'jomo-logo-white.png')).convert('RGBA')
LOGO = LOGO.crop(LOGO.getbbox())

def watermark(im):
    """JOMO Home Interiors logo, bottom-right, ~22% of the width, soft shadow so it reads on light and dark walls."""
    w = max(60, round(im.width * 0.22)); h = round(LOGO.height * w / LOGO.width)
    lg = LOGO.resize((w, h), Image.LANCZOS)
    a = lg.getchannel('A').point(lambda v: int(v * 0.75)); lg.putalpha(a)
    sh = Image.new('RGBA', lg.size, (0, 0, 0, 0)); sh.putalpha(lg.getchannel('A').point(lambda v: int(v * 0.6)))
    sh = sh.filter(ImageFilter.GaussianBlur(max(1, w // 60)))
    m = round(im.width * 0.03)
    base = im.convert('RGBA'); pos = (im.width - w - m, im.height - h - m)
    base.alpha_composite(sh, pos); base.alpha_composite(lg, pos)
    return base.convert('RGB')

def save(im, path, width, q, max_kb=None):
    im = im.copy()
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im = watermark(im)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    while True:
        im.save(path, 'WEBP', quality=q, method=6)
        if not max_kb or os.path.getsize(path) <= max_kb * 1024 or q <= 40: break
        q -= 5
    return im.width, im.height

manifest = []
for client in sorted(os.listdir(SRC), key=nat):
    d = os.path.join(SRC, SRCDIR.get(client, client))
    if not os.path.isdir(d) or client == os.path.basename(ROOT): continue
    files = sorted((f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in EXT), key=nat)
    if client in SELECT: files = [f for f in SELECT[client] if f in files]
    if not files: continue
    cs, imgs, used = slug(SLUG.get(client, client)), [], set()
    files = [f for f in files if slug(os.path.splitext(f)[0]) not in DROP.get(cs, [])]
    if not files: continue
    for f in files:
        name = slug(os.path.splitext(f)[0]) or 'img'
        while name in used: name += '-x'
        used.add(name)
        im = ImageOps.exif_transpose(Image.open(os.path.join(d, f)))
        if (client, f) in ROTATE: im = im.rotate(ROTATE[(client, f)], expand=True)
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
        tw, th = save(im, f'{OUT}/{cs}/thumb/{name}.webp', 600, 75, 60)
        fw, fh = save(im, f'{OUT}/{cs}/full/{name}.webp', 1800, 80)
        imgs.append({'n': name, 'tw': tw, 'th': th, 'fw': fw, 'fh': fh})
    title, b = META.get(client, ('', None))
    manifest.append({'id': cs, 'name': client, 'label': (title + ' ' + DISPLAY.get(client, client)).strip(), 'cover': (slug(os.path.splitext(COVER[client])[0]) if client in COVER else imgs[0]['n']),
                     'builder': {'f': b, 'w': BUILDERS[b][0], 'h': BUILDERS[b][1], 'e': BUILDERS[b][2]} if b else None, 'videos': VIDEOS.get(cs, []), 'images': imgs})
    print(client, len(imgs), flush=True)
# video-only clients (no photo folder); their files already live in public_html/assets/<id>/
manifest += json.load(open(os.path.join(ROOT, 'tools', 'video_clients.json'), encoding='utf-8'))
# gallery order: living, kitchen/dining, TV unit, pooja, bedrooms, rest (tools/order.json)
GALLERY = json.load(open(os.path.join(ROOT, 'tools', 'order.json'), encoding='utf-8'))
for c in manifest:
    seq = GALLERY.get(c['id'], [])
    c['images'].sort(key=lambda i: seq.index(i['n']) if i['n'] in seq else len(seq))
manifest.sort(key=lambda c: ORDER.index(c['id']) if c['id'] in ORDER else len(ORDER))
import shutil
os.makedirs(f'{OUT}/builders', exist_ok=True)
for b in BUILDERS: shutil.copy(os.path.join(ROOT, 'logos', 'builders', f'{b}.{BUILDERS[b][2]}'), f'{OUT}/builders/{b}.{BUILDERS[b][2]}')
with open(f'{OUT}/manifest.json', 'w', encoding='utf-8') as fh:
    json.dump(manifest, fh, ensure_ascii=False, separators=(',', ':'))
