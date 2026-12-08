"""
"Download as Word" for a guide (Dec 8 item 09): turns a guide's Markdown into a .docx file with python-docx.

The admin site is the master copy of the SOPs and the User Manual. This gives staff an editable Word copy, for
example to keep in Google Drive as a back-up or to send to someone without an admin account. Headings, paragraphs,
bold / italic, links, bullet and numbered lists, tables, quotes and the screenshots are kept. Fonts and colours
follow docs/BRAND_RULES.md (Public Sans; Word uses a similar font on a computer that doesn't have it).

Served by guides.register_guides_routes at /guides-docx/<slug>.docx, to signed-in admins only.
"""
import html as html_lib
import io
import os
import re

import mistune
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

GREEN, DARK_GREEN, MUTED = RGBColor(0x00, 0x64, 0x00), RGBColor(0x08, 0x40, 0x08), RGBColor(0x66, 0x76, 0x6A)
FONT = "Public Sans"
FULL_WIDTH, CELL_WIDTH = 6.2, 2.8           # largest picture width in inches, on the page / inside a table
_parse = mistune.create_markdown(renderer='ast', plugins=['table', 'strikethrough'])


def _set_font(style, size=None, color=None, bold=None):
    style.font.name = FONT
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts')
        rpr.append(fonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        fonts.set(qn(attr), FONT)
    for attr in ('w:asciiTheme', 'w:hAnsiTheme', 'w:cstheme', 'w:eastAsiaTheme'):
        fonts.attrib.pop(qn(attr), None)
    if size:
        style.font.size = Pt(size)
    if color is not None:
        style.font.color.rgb = color
    if bold is not None:
        style.font.bold = bold


def _image(url):
    """(picture bytes, width in pixels at 96 dpi) behind a guide image link: a screenshot file (/guides-img/...)
    or an upload (/media/<id>). Word can't show SVG, so an SVG flowchart uses the PNG copy saved next to it
    (drawn at twice the size, for sharp printing)."""
    from utils.admin_docs import GUIDES_DIR
    url = str(url or '').split('?')[0]
    if url.startswith('/guides-img/'):
        root = os.path.join(GUIDES_DIR, 'images')
        path = os.path.abspath(os.path.join(root, url[len('/guides-img/'):]))
        if not path.startswith(root + os.sep):
            return None, None
        if path.endswith('.svg'):
            png = path[:-4] + '.png'
            if os.path.isfile(path) and os.path.isfile(png):
                m = re.search(r'<svg[^>]*\swidth="(\d+)', open(path, encoding='utf-8').read(2000))
                return open(png, 'rb').read(), int(m.group(1)) if m else None
            return None, None
        if os.path.isfile(path):
            return open(path, 'rb').read(), None
    m = re.match(r'^/?media/(\d+)', url)
    if m:
        from database.db_handler import get_uploaded_image
        img = get_uploaded_image(int(m.group(1)))
        if img and img.get('data') is not None:
            return bytes(img['data']), img.get('width')
    return None, None


def _picture_width(data, px, limit):
    try:
        if not px:
            from PIL import Image
            px = Image.open(io.BytesIO(data)).size[0]           # screenshots are 96 dpi
        return Inches(min(limit, max(0.4, px / 96)))
    except Exception:
        return Inches(limit)


def _hyperlink(paragraph, url, text, bold=False, italic=False):
    rel = paragraph.part.relate_to(url, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
                                   is_external=True)
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), rel)
    run = OxmlElement('w:r')
    rpr = OxmlElement('w:rPr')
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '006400')
    underline = OxmlElement('w:u')
    underline.set(qn('w:val'), 'single')
    rpr.extend([color, underline])
    if bold:
        rpr.append(OxmlElement('w:b'))
    if italic:
        rpr.append(OxmlElement('w:i'))
    run.append(rpr)
    t = OxmlElement('w:t')
    t.text = text
    t.set(qn('xml:space'), 'preserve')
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


class _Writer:
    def __init__(self, doc, base_url):
        self.doc, self.base = doc, (base_url or '').rstrip('/')

    def url(self, u):
        u = str(u or '')
        return self.base + u if u.startswith('/') else u

    @staticmethod
    def text_of(nodes):
        out = []
        for n in nodes or []:
            if 'raw' in n:
                out.append(n['raw'])
            out.append(_Writer.text_of(n.get('children')))
        return html_lib.unescape(''.join(out))

    # ------------------------------------------------------------------ inline text
    def inline(self, par, nodes, bold=False, italic=False, strike=False, width=FULL_WIDTH):
        for n in nodes or []:
            t = n['type']
            if t == 'text':
                run = par.add_run(html_lib.unescape(n['raw']))
                run.bold, run.italic, run.font.strike = bold or None, italic or None, strike or None
            elif t == 'strong':
                self.inline(par, n['children'], True, italic, strike, width)
            elif t == 'emphasis':
                self.inline(par, n['children'], bold, True, strike, width)
            elif t == 'strikethrough':
                self.inline(par, n['children'], bold, italic, True, width)
            elif t == 'codespan':
                run = par.add_run(html_lib.unescape(n['raw']))
                run.font.name = 'Consolas'
            elif t == 'link':
                _hyperlink(par, self.url(n['attrs']['url']), self.text_of(n['children']), bold, italic)
            elif t == 'image':
                data, px = _image(n['attrs']['url'])
                if data:
                    try:
                        par.add_run().add_picture(io.BytesIO(data), width=_picture_width(data, px, width))
                        continue
                    except Exception:
                        pass
                par.add_run(f"[Picture: {self.text_of(n['children']) or 'not available'}]").italic = True
            elif t == 'linebreak':
                par.add_run().add_break()
            elif t == 'softbreak':
                par.add_run(' ')
            elif t == 'inline_html':
                if re.match(r'<br\s*/?>', n.get('raw', ''), re.I):
                    par.add_run().add_break()
            elif n.get('children'):
                self.inline(par, n['children'], bold, italic, strike, width)

    # ------------------------------------------------------------------ blocks
    def blocks(self, nodes, list_depth=0, quote=False):
        for n in nodes or []:
            t = n['type']
            if t == 'heading':
                level = min(4, n['attrs']['level'])
                self.inline(self.doc.add_heading(level=level), n['children'])
            elif t in ('paragraph', 'block_text'):
                par = self.doc.add_paragraph(style='Quote' if quote else None)
                only_image = len(n['children']) == 1 and n['children'][0]['type'] == 'image'
                if only_image:
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
                self.inline(par, n['children'])
            elif t == 'list':
                self.list(n, list_depth)
            elif t == 'block_quote':
                self.blocks(n['children'], list_depth, quote=True)
            elif t == 'table':
                self.table(n)
            elif t == 'block_code':
                par = self.doc.add_paragraph()
                run = par.add_run(n.get('raw', '').rstrip('\n'))
                run.font.name, run.font.size = 'Consolas', Pt(9)
            elif t == 'thematic_break':
                self.rule()
            elif t == 'block_html':
                text = re.sub(r'<[^>]+>', '', n.get('raw', '')).strip()
                if text:
                    self.doc.add_paragraph(html_lib.unescape(text))

    def list(self, n, depth):
        ordered = n['attrs'].get('ordered')
        start = n['attrs'].get('start') or 1
        for i, item in enumerate(n['children']):
            first = True
            for child in item.get('children', []):
                if child['type'] == 'list':
                    self.list(child, depth + 1)
                    continue
                if child['type'] not in ('paragraph', 'block_text'):
                    self.blocks([child], depth + 1)
                    continue
                if ordered:          # numbers written out, so every list starts at its own first number
                    par = self.doc.add_paragraph()
                    par.paragraph_format.left_indent = Inches(0.3 + 0.3 * depth)
                    par.paragraph_format.first_line_indent = Inches(-0.25)
                    if first:
                        par.add_run(f"{start + i}.\t")
                else:
                    style = 'List Bullet' + (f' {min(depth + 1, 3)}' if depth else '')
                    par = self.doc.add_paragraph(style=style if first else None)
                    if not first:
                        par.paragraph_format.left_indent = Inches(0.25 + 0.25 * (depth + 1))
                par.paragraph_format.space_after = Pt(2)
                self.inline(par, child['children'])
                first = False

    def table(self, n):
        head = next((c for c in n['children'] if c['type'] == 'table_head'), None)
        body = next((c for c in n['children'] if c['type'] == 'table_body'), {'children': []})
        rows = ([head['children']] if head else []) + [r['children'] for r in body['children']]
        if not rows:
            return
        cols = max(len(r) for r in rows)
        table = self.doc.add_table(rows=len(rows), cols=cols)
        table.style = 'Table Grid'
        for r, cells in enumerate(rows):
            for c, cell in enumerate(cells):
                par = table.cell(r, c).paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                self.inline(par, cell.get('children'), bold=bool(head) and r == 0,
                            width=FULL_WIDTH if cols == 1 else CELL_WIDTH)
            if head and r == 0:
                for c in range(cols):
                    shade = OxmlElement('w:shd')
                    shade.set(qn('w:val'), 'clear')
                    shade.set(qn('w:fill'), 'E8F1DC')
                    table.cell(0, c)._tc.get_or_add_tcPr().append(shade)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)

    def rule(self):
        par = self.doc.add_paragraph()
        borders = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:space', '1'), ('w:color', 'E2E9D8')):
            bottom.set(qn(k), v)
        borders.append(bottom)
        par._p.get_or_add_pPr().append(borders)


def guide_docx(doc_row, body, base_url=''):
    """The .docx file (bytes) for one guide. doc_row: the admin_docs row; body: its Markdown (with SOP links)."""
    from utils.admin_docs import label
    doc = Document()
    for section in doc.sections:
        section.page_width, section.page_height = Mm(210), Mm(297)
        section.left_margin = section.right_margin = Mm(18)
        section.top_margin, section.bottom_margin = Mm(16), Mm(18)
    _set_font(doc.styles['Normal'], 10.5, RGBColor(0x1F, 0x2E, 0x1F))
    for name, size in (('Title', 22), ('Heading 1', 17), ('Heading 2', 14), ('Heading 3', 12), ('Heading 4', 11)):
        _set_font(doc.styles[name], size, DARK_GREEN if name != 'Title' else GREEN, True)
    for name in ('Quote', 'List Bullet', 'List Bullet 2', 'List Bullet 3', 'Table Grid'):
        try:
            _set_font(doc.styles[name])
        except KeyError:
            pass

    title_border = doc.styles['Title'].element.pPr.find(qn('w:pBdr')) if doc.styles['Title'].element.pPr is not None else None
    if title_border is not None:                 # Word's default Title has a blue line under it
        title_border.getparent().remove(title_border)

    kicker = doc.add_paragraph()
    run = kicker.add_run("Allura Enterprise · Website guides")
    run.font.size, run.font.color.rgb, run.bold = Pt(9), MUTED, True
    blocks = [b for b in _parse(body or '') if b['type'] != 'blank_line']
    # Most guides start with their own title as a heading; only add one when the text doesn't
    if not (blocks and blocks[0]['type'] == 'heading' and blocks[0]['attrs']['level'] == 1):
        doc.add_paragraph(label(doc_row), style='Title')
        meta = " · ".join(x for x in (f"Owner: {doc_row['owner']}" if doc_row.get('owner') else None,
                                      doc_row.get('often')) if x) or doc_row.get('summary')
        if meta:
            run = doc.add_paragraph().add_run(meta)
            run.font.color.rgb = MUTED

    _Writer(doc, base_url).blocks(blocks)
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
