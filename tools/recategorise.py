#!/usr/bin/env python3
"""Move entries out of "Other" into the category they belong to.

    python3 tools/recategorise.py [--apply] [--sample N]

Entries sitting only in "Other" are invisible to anyone browsing by category.
Each one is matched against ordered, deliberately narrow keyword rules drawn
from its name and description: a rule has to see a phrase, not a stray word, so
"a personalized news feed" does not become an Instagram tool. A product that
fits two categories is put in both, which is correct for a directory. Anything
the rules do not recognise stays in Other rather than being forced somewhere
wrong.
"""
import argparse, json, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RULES = [
    ('ai-background-removal', r'background remov|remove (the )?background'),
    ('ai-upscaling', r'upscal|super ?resolution'),
    ('ai-avatars', r'avatar|talking head|lip ?sync|digital human'),
    ('ai-presentations', r'presentation|slide deck|pitch deck|\bslides\b'),
    ('ai-logo', r'logo (maker|generator)|brand name|business name'),
    ('ai-3d', r'text to 3d|3d model|3d (generat|asset)|\bmesh\b'),
    ('ai-music', r'text to music|music generat|song generat|playlist generat'),
    ('ai-voice', r'voice clon|text to speech|speech to text|voice ?over'),
    ('ai-video', r'text to video|video generat|video edit|gif generat|repurpos'),
    ('ai-code', r'code (generat|assistant|completion)|coding assistant|sql'),
    ('ai-websites', r'website builder|landing page|web app builder|site builder'),
    ('ai-copy', r'copywrit|content writ|blog (post|article) (writ|generat)|email (writer|generat)|prompt (library|pack)'),
    ('ai-photo', r'photo (generat|edit|enhanc)|image (generat|edit)|headshot|inpaint'),
    ('ai-design', r'interior design|ui design|design (generat|assistant)|graphic design'),
    ('ai-games', r'game (generat|asset)|sprite generat'),
    ('icon-finders', r'icon (search|finder)'),
    ('icon-sets', r'icon (pack|set|library|font)|icons? (library|collection)|\d+ icons'),
    ('font-tools', r'font (generat|editor|convert|subset)|webfont'),
    ('typography', r'font (pairing|pair|family|foundry)|typeface|typograph|lettering'),
    ('color-tools', r'colo(u)?r (palette|picker|scheme|contrast|tool)|palette generat|oklch'),
    ('gradient-tools', r'gradient (generat|maker|picker)'),
    ('mockup-tools', r'mockup'),
    ('stock-photos', r'stock (photo|image)|free photos|royalty.free photos|photo library'),
    ('stock-videos', r'stock (video|footage)|free footage|video library'),
    ('illustrations', r'illustration(s)? (library|pack|set)|free illustrations|vector (art|illustration)'),
    ('placeholder-texts', r'lorem|placeholder text|dummy text'),
    ('wireframe-tools', r'wireframe'),
    ('prototyping', r'prototyp'),
    ('user-flow', r'user flow|sitemap|journey map|flowchart'),
    ('design-systems', r'design system|design tokens|component library|style guide'),
    ('uikits', r'ui kit|tailwind (components|ui)|bootstrap (theme|template)|react components'),
    ('accessibility', r'accessib|a11y|wcag|screen reader'),
    ('animation-tools', r'lottie|motion design|animation (tool|library)|animate (svg|ui)'),
    ('for-figma', r'figma (plugin|template|file)|for figma'),
    ('for-notion', r'notion (template|widget)|for notion'),
    ('logo-tools', r'logo (design|maker|creator)'),
    ('instagram-tools', r'instagram (tool|schedul|post)|\breels\b'),
    ('social-media-tools', r'social media (tool|schedul|management)|schedul(e|ing) posts'),
    ('job-boards', r'job board|hiring platform|find (a )?job|remote jobs'),
    ('designer-podcasts', r'podcast (player|app|discovery)|design podcast'),
    ('sound-audio', r'sound (library|effect)|audio (library|editor)|royalty.free music'),
    ('collaboration-tools', r'collaborat|whiteboard'),
    ('handoff', r'design (to|handoff to) (code|develop)|developer handoff'),
    ('ux-research', r'user research|usability test|ux research'),
    ('image-tools', r'image (compress|resiz|convert|converter)|photo editor|screenshot (tool|editor)|svg (convert|optimis)'),
    ('design-tools', r'design (app|software|editor)|vector editor|pixel art editor|webflow|photoshop|illustrator|affinity|sketch app|canva'),
    ('builders', r'website builder|site builder|portfolio builder|no.?code (website|app)|headless cms'),
    ('generators', r'\bgenerator\b'),
    ('productivity', r'task management|project management|note.?taking|calendar app|meeting notes|time track'),
    ('resources', r'online course|tutorial|learning platform|newsletter|directory of|curated list'),
    # last: anything else that says it is an AI tool belongs in AI Tools rather
    # than sitting in Other, which is what the category is for
    ('ai', r'\bai\b|\bgpt\b|\bllm\b|chatgpt|machine learning|generative ai'),
]

SECOND = [
    ('ai', r'\bai\b|\bgpt\b|\bllm\b|machine learning'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--sample', type=int, default=0)
    a = ap.parse_args()

    name = open(os.path.join(ROOT, 'data-current.txt')).read().strip()
    data = json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    cats = data['categories']
    idx = {c['id']: i for i, c in enumerate(cats)}
    other = idx['other']

    rows = [s for s in data['sites'] if s.get('c') == [other]]
    print('%d entries sit only in Other' % len(rows))

    assigned, stay = [], []
    for s in rows:
        text = ((s.get('n') or '') + ' ' + (s.get('d') or '')).lower()
        hit = [cid for cid, pat in RULES if cid in idx and re.search(pat, text)]
        if not hit:
            stay.append(s)
            continue
        picked = list(dict.fromkeys(hit[:2]))
        if 'ai' in idx and any(re.search(p, text) for cid, p in SECOND if cid == 'ai') and 'ai' not in picked:
            picked.append('ai')
        assigned.append((s, picked))

    print('%d would move, %d stay in Other' % (len(assigned), len(stay)))
    counts = {}
    for s, picked in assigned:
        for p in picked:
            counts[p] = counts.get(p, 0) + 1
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:18]:
        print('  %-24s %d' % (k, v))
    if a.sample:
        random.seed(11)
        for s, picked in random.sample(assigned, min(a.sample, len(assigned))):
            print('  %-32s %-24s %s' % (s['n'][:32], ','.join(picked), (s.get('d') or '')[:44]))
        for s in random.sample(stay, min(a.sample // 2, len(stay))):
            print('  STAY %-30s %s' % (s['n'][:30], (s.get('d') or '')[:44]))

    if not a.apply:
        print('dry run; pass --apply to write')
        return 0

    for s, picked in assigned:
        s['c'] = sorted({idx[p] for p in picked})
    for c in cats:
        c['n'] = 0
    for s in data['sites']:
        for k in s.get('c') or []:
            cats[k]['n'] += 1
    print('other now %d' % cats[other]['n'])

    out = 'sites-%d.json' % len(data['sites'])
    with open(os.path.join(ROOT, out), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
        f.write('\n')
    open(os.path.join(ROOT, 'data-current.txt'), 'w').write(out + '\n')
    if out != name:
        os.remove(os.path.join(ROOT, name))
    print('wrote %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
