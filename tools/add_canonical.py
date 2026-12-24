#!/usr/bin/env python3
"""Add canonical homepages for tools the index only knew through a plugin, a deep
path or a blog post.

    python3 tools/add_canonical.py [--dry]

The alternatives pages need the product's own entry to link to. Figma was in the
index as four community plugins, Notion as "(Notion page)" rows, Webflow as app
listings. This adds the homepage itself, verified live, and leaves the plugin
rows alone.
"""
import argparse, json, os, subprocess, sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

ROWS = [
 ('Figma', 'https://www.figma.com/', 'Collaborative interface design in the browser', ['design-tools', 'prototyping']),
 ('Notion', 'https://www.notion.so/', 'Docs, wikis and project pages in one workspace', ['productivity', 'for-notion']),
 ('Webflow', 'https://webflow.com/', 'Visual web development that outputs clean HTML and CSS', ['builders']),
 ('Framer', 'https://www.framer.com/', 'Design and publish a site without a developer', ['builders', 'design-tools']),
 ('Sketch', 'https://www.sketch.com/', 'Mac design app for interfaces', ['design-tools']),
 ('Tailwind CSS', 'https://tailwindcss.com/', 'Utility-first CSS framework', ['uikits', 'ai-code']),
 ('ElevenLabs', 'https://elevenlabs.io/', 'Text to speech and voice cloning', ['ai-voice']),
 ('Suno', 'https://suno.com/', 'Full songs from a text prompt', ['ai-music']),
 ('Adobe Photoshop', 'https://www.adobe.com/products/photoshop.html', 'Photo editing and compositing', ['image-tools', 'design-tools']),
 ('Adobe Illustrator', 'https://www.adobe.com/products/illustrator.html', 'Vector drawing and illustration', ['design-tools', 'illustrations']),
 ('Adobe Premiere Pro', 'https://www.adobe.com/products/premiere.html', 'Video editing for film and social', ['stock-videos']),
 ('Obsidian', 'https://obsidian.md/', 'Local-first notes in Markdown', ['productivity']),
 ('Claude', 'https://claude.ai/', 'AI assistant for writing and code', ['ai']),
 ('Mistral', 'https://mistral.ai/', 'Open and commercial language models', ['ai']),
 ('Hugging Face', 'https://huggingface.co/', 'Models, datasets and demos', ['ai', 'ai-code']),
 ('Affinity Photo', 'https://affinity.serif.com/photo/', 'Professional photo editing, one payment', ['image-tools']),
 ('Adobe Express', 'https://www.adobe.com/express/', 'Quick graphics and social posts', ['social-media-tools']),
 ('Placeit', 'https://placeit.net/', 'Mockups and design templates', ['mockup-tools']),
 ('Evernote', 'https://evernote.com/', 'Notes and web clipping across devices', ['productivity']),
 ('Final Cut Pro', 'https://www.apple.com/final-cut-pro/', 'Professional video editing on Mac', ['stock-videos']),
 ('CapCut', 'https://www.capcut.com/', 'Video editor for short-form content', ['social-media-tools', 'stock-videos']),
 ('Adobe Color', 'https://color.adobe.com/', 'Colour wheel and palette explorer', ['color-tools']),
 ('PlayHT', 'https://play.ht/', 'Text to speech with cloned voices', ['ai-voice']),
 ('Riffusion', 'https://www.riffusion.com/', 'Generates music and stems from prompts', ['ai-music']),
 ('Coroflot', 'https://www.coroflot.com/', 'Creative portfolios and jobs', ['job-boards', 'inspiration']),
 ('Nicely Done', 'https://nicelydone.club/', 'Product design patterns library', ['inspiration', 'ux-research']),
 ('Screenlane', 'https://pageflows.com/', 'Recorded user flows from real products', ['inspiration']),
 ('Figma Tokens', 'https://tokens.studio/', 'Design tokens inside Figma', ['handoff', 'for-figma']),
 ('Beautiful.ai', 'https://www.beautiful.ai/', 'Slides that lay themselves out', ['ai-presentations']),
 ('Playground', 'https://playground.com/', 'Design tool with a generative image canvas', ['ai-photo', 'ai-design']),
 ('Krea', 'https://www.krea.ai/', 'Real-time image and video generation canvas', ['ai-photo', 'ai-design']),
 ('Adobe Firefly', 'https://firefly.adobe.com/', "Adobe's generative image and video tools", ['ai-photo', 'ai-video']),
 ('Recraft', 'https://www.recraft.ai/', 'Generates vector art and brand images', ['ai-photo', 'ai-design']),
 ('Tilda', 'https://tilda.cc/', 'Block-based website builder', ['builders']),
 ('Dorik', 'https://dorik.com/', 'No-code website builder with AI text', ['builders']),
 ('Clipdrop', 'https://clipdrop.co/', 'Background removal, upscaling and cleanup tools', ['ai-background-removal', 'image-tools']),
 ('Slazzer', 'https://www.slazzer.com/', 'Background removal for photos and cars', ['ai-background-removal']),
 ('Craft', 'https://www.craft.do/', 'Documents and notes with a design eye', ['productivity']),
 ('Beatoven', 'https://www.beatoven.ai/', 'Background music generated for video', ['ai-music']),
 ('Supernova', 'https://www.supernova.io/', 'Design system platform with docs and code', ['design-systems', 'handoff']),
 ('Flowbite', 'https://flowbite.com/', 'Tailwind components and blocks', ['uikits']),
 ('Framer Motion', 'https://www.framer.com/motion/', 'Animation library for React', ['animation-tools']),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    have = {s['u'].rstrip('/') for s in data['sites']}
    cats = {c['id']: i for i, c in enumerate(data['categories'])}
    added, skipped, dead = [], [], []
    for n, u, dsc, cs in ROWS:
        if u.rstrip('/') in have:
            skipped.append(n)
            continue
        r = subprocess.run(['curl', '-sSL', '-o', '/dev/null', '--max-time', '20', '--compressed',
                            '-A', UA, '-w', '%{http_code}', u], capture_output=True, text=True)
        code = (r.stdout or '').strip()
        if not code.startswith('2'):
            dead.append((n, code))
            continue
        bad = [c for c in cs if c not in cats]
        if bad:
            dead.append((n, 'unknown category %s' % bad))
            continue
        data['sites'].append({'n': n, 'u': u, 'd': dsc, 'c': [cats[c] for c in cs]})
        added.append(n)
    print('added %d, already present %d, rejected %d' % (len(added), len(skipped), len(dead)))
    if dead:
        print(' rejected:', dead)
    if a.dry:
        return 0
    for c in data['categories']:
        c['n'] = 0
    for s in data['sites']:
        for k in s.get('c') or []:
            data['categories'][k]['n'] = data['categories'][k]['n'] + 1
    out = 'sites-%d.json' % len(data['sites'])
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('wrote %s: %d sites' % (out, len(data['sites'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
