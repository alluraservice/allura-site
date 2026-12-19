"""
The quotation PDF (Part E · R4-11, Dec 17), in Allura's own format (sample RFQ 2026-070). See utils/quotations.py
for what is template and what is typed per client.

Layout: Sales Quotation template v2.5 (Brand Library). Made on the server with reportlab, so every A4 page has the
same header (logo top-left; "SALES QUOTATION", the Quotation No. typed by staff and the inquiry's ALR ref. on the
right) and footer (ALLURA Enterprise, Head Office | Main Office, contact details, "Page X of Y"), the table's column titles
repeat on each page, and a row that doesn't fit moves to the next page instead of being cut.

Public Sans for every heading and text (Developer decision Dec 17: the only brand font), Allura Green #006400. The fonts
are fixed-weight copies (assets/fonts/pdf, SIL Open Font License) because a PDF can't use the website's .woff2 files.
reportlab is imported inside make_pdf only (512 MB memory limit, see CLAUDE.md).
"""
import io
import os
from datetime import date
from xml.sax.saxutils import escape

from utils import quotations as Q

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FONT_DIR = os.path.join(ROOT, 'assets', 'fonts', 'pdf')
LOGO = os.path.join(ROOT, 'assets', 'logos', 'alluralogo1.png')
GREEN = '#006400'
_fonts_ready = False


def _e(text):
    return escape(str(text or '')).replace('\n', '<br/>')


def _fonts():
    global _fonts_ready
    if _fonts_ready:
        return
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.fonts import addMapping
    for name in ('PublicSans-Regular', 'PublicSans-Bold', 'PublicSans-SemiBold'):
        pdfmetrics.registerFont(TTFont(name, os.path.join(FONT_DIR, name + '.ttf')))
    addMapping('PublicSans', 0, 0, 'PublicSans-Regular')
    addMapping('PublicSans', 1, 0, 'PublicSans-Bold')
    addMapping('PublicSans', 0, 1, 'PublicSans-Regular')
    addMapping('PublicSans', 1, 1, 'PublicSans-Bold')
    _fonts_ready = True


def _small(data, max_px, keep_alpha=False):
    """A picture made smaller for the PDF (sharp at print size, a fraction of the file size): longest side max_px,
    JPEG unless it needs to stay see-through (the logo). Falls back to the original bytes."""
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        img.thumbnail((max_px, max_px))
        out = io.BytesIO()
        if keep_alpha or img.mode in ('RGBA', 'LA', 'P'):
            if keep_alpha:
                img.convert('RGBA').save(out, format='PNG', optimize=True)
            else:                                   # a see-through product photo goes on white
                bg = Image.new('RGB', img.size, 'white')
                rgba = img.convert('RGBA')
                bg.paste(rgba, mask=rgba.split()[-1])
                bg.save(out, format='JPEG', quality=85)
        else:
            img.convert('RGB').save(out, format='JPEG', quality=85)
        return out.getvalue()
    except Exception as e:
        print(f"[quotation_pdf] picture not resized: {e}")
        return data


_logo_cache = []


def _logo_bytes():
    if not _logo_cache:
        with open(LOGO, 'rb') as f:
            _logo_cache.append(_small(f.read(), 700, keep_alpha=True))
    return _logo_cache[0]


def _photo_bytes(url):
    """A line's photo: an uploaded picture (/media/<id>) or a product photo file under assets/."""
    s = str(url or '').strip().lstrip('/')
    if not s:
        return None
    if s.startswith('media/'):
        from database.db_handler import get_uploaded_image
        try:
            img = get_uploaded_image(int(s.split('/', 1)[1].split('?')[0]))
        except (ValueError, IndexError):
            return None
        return _small(bytes(img['data']), 700) if img else None
    path = os.path.abspath(os.path.join(ROOT, s.split('?')[0]))
    if path.startswith(os.path.join(ROOT, 'assets') + os.sep) and os.path.isfile(path):
        with open(path, 'rb') as f:
            return _small(f.read(), 700)
    return None


def make_pdf(doc, t=None):
    """doc: the quotation as saved (see quote_editor.collect). t: Quotations.template(). Returns PDF bytes."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageTemplate, Paragraph, Spacer,
                                    Table, TableStyle)
    _fonts()
    t = t or Q.template()
    site = t['_site']
    green = colors.HexColor(GREEN)
    W, H = A4
    LM = RM = 18 * mm
    TOP, BOTTOM = 40 * mm, 27 * mm

    base = ParagraphStyle('b', fontName='PublicSans-Regular', fontSize=9.5, leading=13)
    bold = ParagraphStyle('bb', parent=base, fontName='PublicSans-Bold')
    small = ParagraphStyle('s', parent=base, fontSize=9, leading=12)
    cell = ParagraphStyle('c', parent=base, fontSize=9, leading=12)
    cell_b = ParagraphStyle('cb', parent=cell, fontName='PublicSans-Bold')
    cell_r = ParagraphStyle('cr', parent=cell, alignment=TA_RIGHT)
    cell_rb = ParagraphStyle('crb', parent=cell_r, fontName='PublicSans-Bold')
    cell_c = ParagraphStyle('cc', parent=cell_b, alignment=TA_CENTER)
    bullet = ParagraphStyle('bul', parent=cell, leftIndent=14, bulletIndent=4, bulletFontName='PublicSans-Regular')
    PS = ('FONTNAME', (0, 0), (-1, -1), 'PublicSans-Regular')   # tables and pages default to Helvetica otherwise
    head = ParagraphStyle('h', parent=base, fontName='PublicSans-Bold', fontSize=12, leading=15, textColor=green)

    computed, _problems = Q.compute(doc.get('lines'))
    extra, grand, grand_label = Q.totals(computed, doc.get('vat') or 'none')
    # a saved quotation keeps the label and bank details it was saved with, so it prints the same later
    qno_line = f"{doc.get('ref_label') or t.get('ref_label') or 'Quotation No.:'} {doc.get('quotation_no') or ''}".strip()
    alr_line = f"Inquiry ref.: {doc['inquiry_ref']}" if doc.get('inquiry_ref') else ''
    bank_src = doc.get('bank') or t

    # ---------------------------------------------------------------- header, footer, page numbers
    logo = ImageReader(io.BytesIO(_logo_bytes()))
    lw, lh = logo.getSize()
    logo_w = 62 * mm
    logo_h = logo_w * lh / lw

    def fit(c, text, font, size, width):
        while size > 5 and c.stringWidth(text, font, size) > width:
            size -= 0.25
        return size

    def footer_runs(c, y, runs, size):
        """Draws [(text, font, colour)] centred on one line, shrinking the size until it fits."""
        width = W - LM - RM
        while size > 5 and sum(c.stringWidth(tx, f, size) for tx, f, _ in runs) > width:
            size -= 0.25
        x = (W - sum(c.stringWidth(tx, f, size) for tx, f, _ in runs)) / 2
        for tx, f, col in runs:
            c.setFont(f, size)
            c.setFillColor(col)
            c.drawString(x, y, tx)
            x += c.stringWidth(tx, f, size)

    def on_page(c, _doc):
        # No DRAFT label or watermark (Developer decision Dec 17)
        c.saveState()
        c.drawImage(logo, LM - 2 * mm, H - 12 * mm - logo_h, logo_w, logo_h, mask='auto')
        c.setFillColor(green)
        c.setFont('PublicSans-Bold', 17)
        c.drawRightString(W - RM, H - 19 * mm, "SALES QUOTATION")
        c.setFillColor(colors.black)
        c.setFont('PublicSans-Bold', 10)
        c.drawRightString(W - RM, H - 25 * mm, qno_line)
        if alr_line:
            c.setFont('PublicSans-Regular', 9)
            c.drawRightString(W - RM, H - 29.6 * mm, alr_line)
        # footer
        black, g = colors.black, green
        y = 17 * mm
        footer_runs(c, y, [("ALLURA Enterprise", 'PublicSans-Bold', g)], 9)
        offices = []
        head = t.get('footer_head_office') or site.get('head_office')      # Quotation settings, else Site settings
        main = t.get('footer_main_office') or site.get('main_office')
        if head:
            offices += [("Head Office: ", 'PublicSans-Bold', g), (' '.join(head.split()), 'PublicSans-Regular', black)]
        if main:
            if offices:
                offices.append(("  |  ", 'PublicSans-Bold', black))
            offices += [("Main Office: ", 'PublicSans-Bold', g), (' '.join(main.split()), 'PublicSans-Regular', black)]
        if offices:
            footer_runs(c, y - 3.6 * mm, offices, 7)
        contact = [("Contact Details: ", 'PublicSans-Bold', black)]
        for i, part in enumerate(p for p in (site.get('phone'), f"E-mail: {site['email']}" if site.get('email') else '',
                                             site.get('website')) if p):
            if i:
                contact.append(("  |  ", 'PublicSans-Bold', black))
            contact.append((part, 'PublicSans-Regular', black))
        footer_runs(c, y - 7.2 * mm, contact, 7)
        c.restoreState()

    class NumberedCanvas(rl_canvas.Canvas):
        """'Page X of Y' needs the page count, so pages are kept and numbered when the file is finished."""
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._pages = []

        def showPage(self):
            self._pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            n = len(self._pages)
            for state in self._pages:
                self.__dict__.update(state)
                self.setFont('PublicSans-Regular', 9)
                label = f"Page {self._pageNumber} of {n}"
                self.drawRightString(W - RM, 8 * mm, label)
                super().showPage()
            super().save()

    # ---------------------------------------------------------------- body
    story = []
    try:
        d = date.fromisoformat(str(doc.get('date') or ''))
        story.append(Paragraph(f"{d.strftime('%B')} {d.day}, {d.year}", base))
    except ValueError:
        pass
    story.append(Spacer(1, 5 * mm))
    r = doc.get('recipient') or {}
    if r.get('name'):
        story.append(Paragraph(_e(r['name']), bold))
    for k in ('title', 'institution', 'address'):
        if (r.get(k) or '').strip():
            story.append(Paragraph(_e(r[k]), base))
    story.append(Spacer(1, 5 * mm))
    if (doc.get('salutation') or '').strip():
        story.append(Paragraph(_e(doc['salutation']), base))
        story.append(Spacer(1, 4 * mm))
    for para in str(doc.get('opening') or '').replace('\r\n', '\n').split('\n\n'):
        if para.strip():
            story.append(Paragraph(_e(para.strip()), base))
            story.append(Spacer(1, 3.5 * mm))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("<u>OFFER SUMMARY:</u>", head))
    story.append(Spacer(1, 2.5 * mm))

    # ---------------------------------------------------------------- the offer table
    cw = [14 * mm, 82 * mm, 17 * mm, 28 * mm, 33 * mm]
    rows = [[Paragraph("Item", cell_c), Paragraph("Description", cell_c), Paragraph("Qty", cell_c),
             Paragraph("Unit Price", cell_c), Paragraph("Total Price", cell_c)]]
    style = [('BOX', (0, 0), (-1, -1), 0.8, colors.black),
             ('LINEAFTER', (0, 0), (3, -1), 0.6, colors.black),
             ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.black),
             ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EEF4EA')),
             ('VALIGN', (0, 0), (-1, -1), 'TOP'),
             ('TOPPADDING', (0, 0), (-1, -1), 1.6), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.6),
             ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
             ('LINEBELOW', (0, 'splitlast'), (-1, 'splitlast'), 0.8, colors.black),
             ('LINEABOVE', (0, 'splitfirst'), (-1, 'splitfirst'), 0.8, colors.black)]
    for c in computed:
        first = len(rows)
        q = '' if c['qty'] is None else (Q.qty_text(c['qty']) + (f" {c['unit']}" if c['unit'] else ''))
        lp = c['line_price'] if c['kind'] == 'item' else c['unit_price']
        title = "<br/>".join(_e(x) for x in [c['title']] + c['sub'] if x)
        rows.append([Paragraph(f"{c['no']}." if c['no'] else '', cell_b), Paragraph(title, cell_b),
                     Paragraph(_e(q), cell_b), Paragraph(Q.money(lp) if lp is not None else '', cell_r),
                     Paragraph(f"Php {Q.money(c['total'])}" if c['total'] is not None else '', cell_rb)])
        data = _photo_bytes(c.get('photo'))
        if data:
            try:
                img = ImageReader(io.BytesIO(data))
                iw, ih = img.getSize()
                scale = min(50 * mm / iw, 38 * mm / ih)
                rows.append(['', Image(io.BytesIO(data), iw * scale, ih * scale, hAlign='LEFT'), '', '', ''])
            except Exception as e:                       # an unreadable photo is left out, the line still prints
                print(f"[quotation_pdf] photo skipped: {e}")
        for b in c['blocks']:
            if b[0] == 'gap':
                rows.append(['', Spacer(1, 2 * mm), '', '', ''])
            elif b[0] == 'head':
                rows.append(['', Paragraph(_e(b[1]), cell_b), '', '', ''])
            else:
                rows.append(['', Paragraph(_e(b[1]), bullet, bulletText='•'), '',
                             Paragraph(Q.money(b[2]) if b[2] is not None else '', cell_r), ''])
        if len(rows) - 1 > first:
            style.append(('BOTTOMPADDING', (0, first), (-1, first), 4))
            # Keep an item on one page (no row cut between pages, Dec 17): its rows move to the next page together,
            # unless the item alone is taller than about one page, which then continues on the next page.
            tall = 0
            for r in rows[first:]:
                cell = r[1]
                tall += (cell.wrap(cw[1] - 8, H)[1] if hasattr(cell, 'wrap') else 0) + 3.2
            if tall < 0.75 * (H - 75 * mm):
                style.append(('NOSPLIT', (0, first), (-1, len(rows) - 1)))
        style.append(('LINEBELOW', (0, len(rows) - 1), (-1, len(rows) - 1), 0.8, colors.black))
        style.append(('BOTTOMPADDING', (0, len(rows) - 1), (-1, len(rows) - 1), 6))
    for label, amount in extra:
        rows.append([Paragraph(_e(label), cell_r), '', '', '', Paragraph(Q.money(amount), cell_r)])
        style.append(('SPAN', (0, len(rows) - 1), (3, len(rows) - 1)))
    rows.append([Paragraph(_e(grand_label), cell_rb), '', '', '', Paragraph(f"Php {Q.money(grand)}", cell_rb)])
    style += [('SPAN', (0, len(rows) - 1), (3, len(rows) - 1)),
              ('LINEABOVE', (0, len(rows) - 1), (-1, len(rows) - 1), 0.8, colors.black),
              ('BACKGROUND', (0, len(rows) - 1), (-1, len(rows) - 1), colors.HexColor('#EEF4EA'))]
    table = Table(rows, colWidths=cw, repeatRows=1, splitByRow=1)
    table.setStyle(TableStyle([PS] + style))
    story.append(table)

    # ---------------------------------------------------------------- terms, bank, closing
    terms = doc.get('terms') or {}
    term_rows = [[Paragraph(f"<b>{_e(label)}:</b>", base), Paragraph(_e(terms[key]), base)]
                 for key, label in Q.TERMS if (terms.get(key) or '').strip()]
    b = bank_src
    bank = [x for x in (f"Bank Name: {b.get('bank_name')}" if b.get('bank_name') else '',
                        f"Account Name: {b.get('account_name')}" if b.get('account_name') else '',
                        f"{b.get('account_label') or 'Account No.'}: {b.get('account_number')}" if b.get('account_number') else '')
            if x]
    if bank:
        term_rows.append([Paragraph("<b>Bank Details:</b>", base), Paragraph("<br/>".join(_e(x) for x in bank), base)])
    if term_rows:
        story.append(Spacer(1, 8 * mm))
        tt = Table(term_rows, colWidths=[42 * mm, W - LM - RM - 42 * mm])
        tt.setStyle(TableStyle([PS, ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
        story.append(KeepTogether([Paragraph("<u>Terms and Conditions:</u>", head), Spacer(1, 3 * mm), tt]))
    if (doc.get('closing') or '').strip():
        story += [Spacer(1, 6 * mm), Paragraph(_e(doc['closing']), base)]

    # ---------------------------------------------------------------- signatories
    sig = doc.get('signatories') or {}

    # D18-05: each signatory is one fixed-size block with real drawn lines (not underscores): the signature line and
    # the Designation line are the same length and end at the same point, so the three blocks line up exactly.
    from reportlab.platypus import Flowable

    SIG_W, SIG_SPACE = 64 * mm, 18 * mm             # line length; room above the line to sign (or for D18-06's image)

    class SigBlock(Flowable):
        def __init__(self, caption, caption_bold, p):
            super().__init__()
            self.caption, self.caption_bold, self.p = caption, caption_bold, p or {}
            self.img = _sig_image(self.p.get('image_id'))
            self.width, self.height = SIG_W + 4 * mm, 9 * mm + SIG_SPACE + 16 * mm

        def wrap(self, aw, ah):
            return self.width, self.height

        def draw(self):
            c, p = self.canv, self.p
            name, title = (p.get('name') or '').strip(), (p.get('title') or '').strip()
            y = self.height - 4 * mm
            c.setFillColor(colors.black)
            c.setFont('PublicSans-Bold' if self.caption_bold else 'PublicSans-Regular', 9.5)
            c.drawString(0, y, self.caption)
            line_y = y - 5 * mm - SIG_SPACE
            if self.img is not None:                                         # D18-06: the signature, on the line
                iw, ih = self.img.getSize()
                scale = min(SIG_SPACE / ih, SIG_W / iw)
                c.drawImage(self.img, 2 * mm, line_y + 0.5 * mm, iw * scale, ih * scale, mask='auto')
            c.setStrokeColor(colors.black)
            c.setLineWidth(0.8)
            c.line(0, line_y, SIG_W, line_y)                                  # signature line
            c.setFont('PublicSans-Bold', 9.5)
            c.drawString(0, line_y - 4.2 * mm, name or "Signature Over Printed Name/Date")
            d_y = line_y - 11 * mm
            c.setFont('PublicSans-Bold', 9.5)
            label = "Designation:"
            c.drawString(0, d_y, label)
            x0 = c.stringWidth(label, 'PublicSans-Bold', 9.5) + 2 * mm
            c.line(x0, d_y - 1.2 * mm, SIG_W, d_y - 1.2 * mm)                 # designation line, same end point
            if title:
                c.setFont('PublicSans-Regular', 9.5)
                c.drawString(x0 + 1 * mm, d_y, title[:60])

    def _sig_image(image_id):
        """D18-06: the signatory's image (signature_images), or None: then the line stays blank to sign by hand."""
        if not image_id:
            return None
        try:
            from utils import signatures
            row = signatures.get(image_id)
            return ImageReader(io.BytesIO(bytes(row['data']))) if row else None
        except Exception:
            return None

    def person(caption, who, caption_bold=False):
        return SigBlock(caption, caption_bold, sig.get(who))

    # D19-01: "Reviewed and recommended by" is for the client to fill in and sign, so it is always printed blank
    def client_block():
        return SigBlock("Reviewed and recommended by:", True, {})

    # D19-02: only the signatories switched on are printed (a house account has no Checked by)
    from utils.quotations import signer_on
    ours = [person(cap, who) for cap, who in (("Prepared by,", 'prepared'), ("Checked by,", 'checked'))
            if signer_on(doc, who)]
    grid = [[ours[0] if ours else '', client_block()]] + ([[ours[1], '']] if len(ours) > 1 else [])
    sig_table = Table(grid,
                      colWidths=[(W - LM - RM) / 2] * 2)
    sig_table.setStyle(TableStyle([PS, ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                   ('BOTTOMPADDING', (0, 0), (-1, -1), 8 * mm)]))
    story += [Spacer(1, 10 * mm), KeepTogether(sig_table)]

    # ---------------------------------------------------------------- build
    buf = io.BytesIO()
    pdf = BaseDocTemplate(buf, pagesize=A4, initialFontName='PublicSans-Regular', leftMargin=LM, rightMargin=RM, topMargin=TOP, bottomMargin=BOTTOM,
                          title=f"Sales Quotation {doc.get('quotation_no') or ''}".strip(),
                          author=site.get('company_name') or "Allura Enterprise")
    frame = Frame(LM, BOTTOM, W - LM - RM, H - TOP - BOTTOM, id='body', leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    pdf.addPageTemplates([PageTemplate(id='q', frames=[frame], onPage=on_page)])
    pdf.build(story, canvasmaker=NumberedCanvas)
    return buf.getvalue()
