"""
Builds the admin Guides pages (Admin › Help › Guides, UAT D-19) from the Google Drive export.

    python scripts/build_guides.py ~/Downloads/allura-guides-source        (run from the project root)

Input: the "allura-guides-source" folder exported from Google Drive (README.md, 00_Start_Here.md,
sops_and_manual/*.md with images_sops/ and images_manual/, social_media/*.md and *.csv).
Output (committed with the code, read by public_site/pages/admin/guides.py):
    public_site/guides/pages.json          list of pages: slug, group, title, owner, sections...
    public_site/guides/content/<slug>.md   one Markdown file per page
    public_site/guides/images/...          the screenshots (served only to signed-in admins)
    public_site/guides/social_posts.json   launch posts and captions (Social Media Files page)

What the build changes in the text (nothing else; the wording is kept as written):
- splits the SOPs into one page per SOP and the User Manual into one page per chapter;
- replaces every docs.google.com link (and the documents' own table-of-contents links) with a link
  to the matching Guides page, matched by the link text ("SOP-03", "4.3 Replies", "User Manual ch. 6");
  a link that can't be matched stops the build, so no broken link is published;
- makes every plain "SOP-07" mention (Related SOPs and anywhere in the text) a link to that SOP's page (C-04);
  headings, existing links, code and a page's mention of itself are left as they are;
- points images at the protected image route;
- draws the SOP flowcharts (sops_and_manual/flowcharts/*.drawio) as sharp SVG pictures and uses them instead of the
  small, blurry PNG copies in the Google Docs export (scripts/flowchart_svg.py); "00_..." is the overview on the
  "About these SOPs" page, "SOP-07_..." goes on SOP-07;
- uses the screenshots in scripts/guides_overrides/images/<folder>/ instead of the export's copies with the same
  file name (the User Manual's 23 pictures were retaken from the current site at double resolution, Nov 28, 2026);
- applies scripts/guides_overrides/corrections.json: text fixes so the manual matches the current site (each
  figure's caption and numbered table, and a few sentences). A fix already in the export is skipped; a fix whose
  original text is gone stops the build, so nothing is silently lost;
- writes "Allura Bot" for "AlluBot" (the chat helper's name since the Round 1 UAT).

Since Dec 8 (item 09) the guides are edited in the admin site (Admin › Guides › Edit) and stored in the database
(admin_docs, utils/admin_docs.py); the database is the master copy. The files written here only fill the database
with guides it doesn't have yet (on app start, database/admin_schema.py), so re-running this never overwrites a guide
that was edited or hidden in the admin site. Use it only to bring in a brand-new document from Drive.
The PNG copy next to each SOP flowchart (images/sops/*.png, used by "Download as Word", since Word can't show SVG)
is kept when this runs; if a flowchart changes, save a new PNG of it next to the SVG (twice the SVG's size).
"""
import csv
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flowchart_svg import drawio_to_svg      # noqa: E402  (scripts/flowchart_svg.py)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'public_site', 'guides')
IMG_ROUTE = '/guides-img'
OVERRIDES = os.path.join(ROOT, 'scripts', 'guides_overrides')
PAGE_ROUTE = '/admin/guides'

GOOGLE_LINK = re.compile(r'\[([^\]]*)\]\((https://docs\.google\.com/document/[^)]*|#(?:bookmark|heading)=[^)]*)\)')
IMAGE_USE = re.compile(r'!\[([^\]]*)\]\[(image\d+)\]')
IMAGE_DEF = re.compile(r'^\[(image\d+)\]:\s*(\S+)\s*$', re.M)
# Parts of a line that must not get SOP links: existing links / images, inline code, HTML tags, bare URLs
NO_LINK_PARTS = re.compile(r'!?\[[^\]]*\]\([^)]*\)|`[^`]*`|<[^>]+>|https?://\S+')
SOP_MENTION = re.compile(r'(?<![\w/#\[-])SOP-(\d{1,2})(?![\w-])')


def plain(text):
    """Heading or link text without Markdown marks: '**4\\. Inquiries**' -> '4. Inquiries'."""
    text = re.sub(r'\\(.)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    return ' '.join(text.replace('**', '').replace('↗', '').split())


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', plain(text).lower()).strip('-')[:60] or 'section'


def rename_bot(text):
    return text.replace('AlluBot', 'Allura Bot')


def tidy_escapes(md):
    """Google's export escapes characters that need no escaping; Dash's Markdown would show the backslash.
    '\\<' and '\\>' become HTML entities so text like <commit id> can never be read as a tag."""
    return md.replace('\\:', ':').replace('\\=', '=').replace('\\<', '&lt;').replace('\\>', '&gt;')


def split_top(md):
    """[(heading_line or None, body_lines)] split on level-1 headings."""
    parts, head, body = [], None, []
    for line in md.split('\n'):
        if re.match(r'^# ', line):
            parts.append((head, body))
            head, body = line, []
        else:
            body.append(line)
    parts.append((head, body))
    return parts


class Builder:
    def __init__(self, src):
        self.src = src
        self.pages = []          # dicts; 'md' holds the text until written
        self.titles = {}         # plain heading text (lower) -> (slug, anchor)
        self.missing = []

    # ---------------------------------------------------------------- pages
    def add(self, slug, group, title, md, image_dir, number=None, **extra):
        self.pages.append(dict(slug=slug, group=group, title=rename_bot(title), number=number,
                               md=tidy_escapes(rename_bot(md)), image_dir=image_dir, **extra))

    def build_sops(self, path):
        md = open(path, encoding='utf-8').read()
        parts = split_top(md)
        about, sops, toc = [], [], {}
        for head, body in parts:
            text = '\n'.join(([head] if head else []) + body)
            title = plain(head[2:]) if head else ''
            m = re.match(r'SOP-(\d+)\s+(.*)', title)
            if m:
                sops.append((int(m.group(1)), m.group(2), text))
            else:
                about.append(text)
        # Owner / how often from the table of contents
        for row in re.findall(r'^\|\s*\[SOP-(\d+)\][^|]*\|[^|]*\|([^|]*)\|([^|]*)\|', md, re.M):
            toc[int(row[0])] = (plain(row[1]), plain(row[2]))
        self.add('sops-about', 'sop', "About these SOPs", '\n'.join(about), 'sops',
                 summary="How to use the SOPs, roles, key links and revision history.")
        for n, title, text in sops:
            owner, often = toc.get(n, ('', ''))
            self.add(f'sop-{n:02d}', 'sop', title, text, 'sops', number=f'SOP-{n:02d}', owner=owner, often=often)

    def build_manual(self, path):
        md = open(path, encoding='utf-8').read()
        about, chapters = [], []
        for head, body in split_top(md):
            text = '\n'.join(([head] if head else []) + body)
            title = plain(head[2:]) if head else ''
            m = re.match(r'(\d+)\.\s+(.*)', title)
            if m:
                chapters.append((int(m.group(1)), m.group(2), text))
            else:
                about.append(text)
        self.add('manual-about', 'manual', "About the User Manual", '\n'.join(about), 'manual',
                 summary="What the manual covers, how to read it, and its revision history.")
        for n, title, text in chapters:
            self.add(f'manual-{n}', 'manual', title, text, 'manual', number=f'Chapter {n}')

    # ---------------------------------------------------------------- headings, anchors
    def anchor_headings(self):
        for p in self.pages:
            used, sections, anchors, out = set(), [], [], []
            for line in p['md'].split('\n'):
                m = re.match(r'^(#{1,4})\s+(.*)$', line)
                if not m:
                    out.append(line)
                    continue
                level, text = len(m.group(1)), m.group(2)
                title = plain(text)
                num = re.match(r'^(\d+(?:\.\d+)*)\.?\s', title + ' ')
                anchor = ('s-' + num.group(1).replace('.', '-')) if num else 'h-' + slugify(title)
                base, i = anchor, 2
                while anchor in used:
                    anchor, i = f'{base}-{i}', i + 1
                used.add(anchor)
                self.titles.setdefault(title.lower(), (p['slug'], anchor))
                if level == 2:
                    sections.append({'id': anchor, 'title': title})
                anchors.append(anchor)
                out.append(line)
            # Dash's Markdown can't carry ids on headings, so the page sets them in the browser from this
            # list (one id per heading, in order); links like manual-4#s-4-3 then land on the right section.
            p['md'], p['sections'], p['anchors'] = '\n'.join(out), sections, anchors
        for p in self.pages:                       # page titles too ("Making New Materials with the Brand Bible")
            self.titles.setdefault(p['title'].lower(), (p['slug'], None))

    # ---------------------------------------------------------------- links
    def target(self, text):
        t = plain(rename_bot(text))
        m = re.match(r'^SOP-(\d+)', t)
        if m:
            return f'{PAGE_ROUTE}/sop-{int(m.group(1)):02d}'
        if re.match(r'^Allura Website User Manual', t):
            return f'{PAGE_ROUTE}/manual-about'
        if re.match(r'^Allura Website SOPs', t):
            return f'{PAGE_ROUTE}/sops-about'
        m = re.match(r'^(?:User Manual\s+)?(?:ch\.\s*)?(\d+)(?:\.(\d+))?(?:\.)?(?:\s|$)', t)
        if m:
            ch, sec = m.group(1), m.group(2)
            return f'{PAGE_ROUTE}/manual-{ch}' + (f'#s-{ch}-{sec}' if sec else '')
        hit = self.titles.get(t.lower())
        if not hit:     # short link text for a longer heading: "Roles" -> "Roles used in these SOPs"
            starts = [v for k, v in self.titles.items() if k.startswith(t.lower() + ' ')]
            hit = starts[0] if len(starts) == 1 else None
        if hit:
            return f'{PAGE_ROUTE}/{hit[0]}' + (f'#{hit[1]}' if hit[1] else '')
        return None

    def rewrite_links(self):
        for p in self.pages:
            def repl(m, p=p):
                url = self.target(m.group(1))
                if not url:
                    self.missing.append(f"{p['slug']}: [{m.group(1)}]({m.group(2)[:60]}…)")
                    return m.group(0)
                return f'[{m.group(1)}]({url})'
            p['md'] = GOOGLE_LINK.sub(repl, p['md'])

    def link_sop_mentions(self):
        """C-04: "SOP-09" in the text becomes [SOP-09](/admin/guides/sop-09), when that SOP page exists."""
        slugs = {p['slug'] for p in self.pages}

        def link_text(text, own):
            def repl(m):
                slug = f'sop-{int(m.group(1)):02d}'
                if slug == own or slug not in slugs:
                    return m.group(0)
                return f'[{m.group(0)}]({PAGE_ROUTE}/{slug})'
            return SOP_MENTION.sub(repl, text)

        for p in self.pages:
            lines, in_code = [], False
            for line in p['md'].split('\n'):
                if line.lstrip().startswith('```'):
                    in_code = not in_code
                if in_code or line.lstrip().startswith('#'):          # code blocks and headings stay as they are
                    lines.append(line)
                    continue
                out, last = [], 0
                for m in NO_LINK_PARTS.finditer(line):
                    out.append(link_text(line[last:m.start()], p['slug']))
                    out.append(m.group(0))
                    last = m.end()
                out.append(link_text(line[last:], p['slug']))
                lines.append(''.join(out))
            p['md'] = '\n'.join(lines)

    # ---------------------------------------------------------------- corrections
    def apply_corrections(self):
        """Text fixes from scripts/guides_overrides/corrections.json (see the notes at the top of this file)."""
        path = os.path.join(OVERRIDES, 'corrections.json')
        if not os.path.isfile(path):
            return 0
        done = 0
        for c in json.load(open(path, encoding='utf-8')).get('corrections', []):
            page = next((p for p in self.pages if p['slug'] == c['page']), None)
            if page and c['old'] in page['md']:
                page['md'] = page['md'].replace(c['old'], c['new'], 1)
                done += 1
            elif not (page and c['new'] in page['md']):          # neither the old text nor the fix: say so
                self.missing.append(f"correction for {c['page']} no longer fits: {c.get('why') or c['old'][:60]}")
        return done

    # ---------------------------------------------------------------- flowcharts
    def use_flowcharts(self, folder):
        """Each SOP page's first picture is its flowchart: replace it with the SVG drawn from the .drawio file."""
        self.svgs = {}
        if not os.path.isdir(folder):
            return 0
        for f in sorted(os.listdir(folder)):
            if not f.endswith('.drawio'):
                continue
            stem = f[:-len('.drawio')]
            m = re.match(r'SOP-(\d+)', stem)
            slug = f'sop-{int(m.group(1)):02d}' if m else ('sops-about' if stem.startswith('00') else None)
            page = next((p for p in self.pages if p['slug'] == slug), None)
            use = IMAGE_USE.search(page['md']) if page else None
            if not use:
                self.missing.append(f"flowchart {f}: no SOP page with a picture to replace")
                continue
            name = slugify(stem) + '.svg'
            alt = use.group(1) or f"{page['title']}: flowchart"
            page['md'] = page['md'][:use.start()] + f'![{alt}]({IMG_ROUTE}/sops/{name})' + page['md'][use.end():]
            self.svgs[name] = drawio_to_svg(open(os.path.join(folder, f), encoding='utf-8').read())
        return len(self.svgs)

    # ---------------------------------------------------------------- images
    def images(self, source_md_paths):
        """Copy the images each page uses and point it at the protected route."""
        defs = {}
        for key, path in source_md_paths.items():
            text = open(path, encoding='utf-8').read()
            for name, rel in IMAGE_DEF.findall(text):
                for base in (self.src, os.path.dirname(path)):
                    full = os.path.join(base, rel)
                    if os.path.isfile(full):
                        defs[(key, name)] = full
                        break
        for p in self.pages:
            key = p['image_dir']

            def repl(m, key=key, p=p):
                full = defs.get((key, m.group(2)))
                if not full:
                    self.missing.append(f"{p['slug']}: image {m.group(2)} not found")
                    return ''
                dest_dir = os.path.join(OUT, 'images', key)
                os.makedirs(dest_dir, exist_ok=True)
                sharp = os.path.join(OVERRIDES, 'images', key, os.path.basename(full))   # retaken screenshot, if any
                shutil.copyfile(sharp if os.path.isfile(sharp) else full, os.path.join(dest_dir, os.path.basename(full)))
                alt = m.group(1) or f"{p['title']}: screenshot"
                return f'![{alt}]({IMG_ROUTE}/{key}/{os.path.basename(full)})'
            p['md'] = IMAGE_USE.sub(repl, p['md'])
            p['md'] = IMAGE_DEF.sub('', p['md']).rstrip() + '\n'

    # ---------------------------------------------------------------- write
    def write(self):
        content = os.path.join(OUT, 'content')
        anchors_ok = {p['slug']: set(p['anchors']) for p in self.pages}
        for p in self.pages:            # every rewritten link must land on a real page and section
            for slug, anc in re.findall(r'\]\(/admin/guides/([a-z0-9-]+)(?:#([a-z0-9-]+))?\)', p['md']):
                if slug not in anchors_ok or (anc and anc not in anchors_ok[slug]):
                    self.missing.append(f"{p['slug']}: link to {slug}#{anc} has no target")
        # The PNG copies of the flowcharts (for "Download as Word") are not made by this build: keep them
        sops_dir = os.path.join(OUT, 'images', 'sops')
        keep_png = {n: open(os.path.join(sops_dir, n), 'rb').read() for n in os.listdir(sops_dir)
                    if n.endswith('.png')} if os.path.isdir(sops_dir) else {}
        for d in (content, os.path.join(OUT, 'images')):
            if os.path.isdir(d):
                shutil.rmtree(d)
        os.makedirs(content)
        os.makedirs(os.path.join(OUT, 'images', 'sops'), exist_ok=True)
        for name, svg in getattr(self, 'svgs', {}).items():
            with open(os.path.join(OUT, 'images', 'sops', name), 'w', encoding='utf-8') as f:
                f.write(svg)
        for name, data in keep_png.items():
            with open(os.path.join(OUT, 'images', 'sops', name), 'wb') as f:
                f.write(data)
        self.images({'sops': os.path.join(self.src, 'sops_and_manual', 'Allura_Website_SOPs_v0.2.md'),
                     'manual': os.path.join(self.src, 'sops_and_manual', 'Allura_Website_User_Manual_v0.2.md'),
                     'start': os.path.join(self.src, '00_Start_Here.md'),
                     'plan': os.path.join(self.src, 'social_media', 'Allura_Social_Media_Plan_v1.0.md')})
        index = []
        for p in self.pages:
            with open(os.path.join(content, f"{p['slug']}.md"), 'w', encoding='utf-8') as f:
                f.write(p['md'])
            index.append({k: v for k, v in p.items() if k not in ('md', 'image_dir') and v is not None})
        with open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=1)


def social_posts(src):
    """Launch posts and captions from the CSV export (Facebook and LinkedIn tabs)."""
    path = os.path.join(src, 'social_media', 'Launch_Posts_and_Captions.csv')
    posts = []
    for row in csv.reader(open(path, encoding='utf-8')):
        if len(row) >= 7 and row[0] in ('Facebook', 'LinkedIn') and row[1].isdigit():
            posts.append({'platform': row[0], 'no': row[1], 'post': row[2], 'schedule': row[3],
                          'file': row[4], 'link': row[5], 'caption': rename_bot(row[6])})
    with open(os.path.join(OUT, 'social_posts.json'), 'w', encoding='utf-8') as f:
        json.dump(posts, f, ensure_ascii=False, indent=1)
    return len(posts)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = os.path.abspath(os.path.expanduser(sys.argv[1]))
    if os.path.isdir(os.path.join(src, 'allura-guides-source')):
        src = os.path.join(src, 'allura-guides-source')
    b = Builder(src)
    b.build_sops(os.path.join(src, 'sops_and_manual', 'Allura_Website_SOPs_v0.2.md'))
    b.build_manual(os.path.join(src, 'sops_and_manual', 'Allura_Website_User_Manual_v0.2.md'))
    b.add('start-here', 'other', "Start Here: Allura Website Files in Google Drive",
          open(os.path.join(src, '00_Start_Here.md'), encoding='utf-8').read(), 'start',
          summary="What is in each Google Drive folder and which one to open.")
    b.add('social-media-plan', 'other', "Social Media Plan (v1.0)",
          open(os.path.join(src, 'social_media', 'Allura_Social_Media_Plan_v1.0.md'), encoding='utf-8').read(), 'plan',
          summary="Channels, audiences, what we post, approval workflow and roles.")
    b.anchor_headings()
    b.rewrite_links()
    b.link_sop_mentions()
    n_charts = b.use_flowcharts(os.path.join(src, 'sops_and_manual', 'flowcharts'))
    n_fixes = b.apply_corrections()
    os.makedirs(OUT, exist_ok=True)
    b.write()
    n_posts = social_posts(src)
    left = [p['slug'] for p in b.pages if 'docs.google.com/document' in open(
        os.path.join(OUT, 'content', p['slug'] + '.md'), encoding='utf-8').read()]
    if b.missing or left:
        print("NOT FINISHED. These links or images could not be matched:\n  " + "\n  ".join(b.missing + left))
        sys.exit(1)
    print(f"Built {len(b.pages)} guide pages ({n_charts} flowcharts as SVG, {n_fixes} text corrections) and {n_posts} social media posts "
          f"into {os.path.relpath(OUT, ROOT)}/")
    print("Guides already in the database (Admin › Guides) are not changed; only new ones are added on the next app start.")


if __name__ == '__main__':
    main()
