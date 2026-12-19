"""
The quotation as a Word file (D18-07, Dec 18): "Save as Word (.docx)" next to the PDF, for when staff need to edit the
final wording in Word. Same content and layout as the PDF (utils/quotation_pdf.py, Sales Quotation template v2.5):

- A4, Public Sans (the two font files are embedded in the .docx, so it looks the same on a computer without the font);
- header on every page: logo, SALES QUOTATION, Quotation No., Inquiry ref.;
- date, client, greeting and opening; the Offer Summary table (column titles repeat on each page, an item's rows stay
  together, photo, details, part prices, VAT and total);
- Terms and Conditions with the bank details, closing paragraph;
- the three signatory blocks with drawn lines of equal length (D18-05) and the signature images (D18-06);
- footer on every page: ALLURA Enterprise, Head Office | Main Office, contact details, Page X of Y (Word fields).

python-docx is imported inside make_docx only (512 MB memory limit, see CLAUDE.md).
"""
import io
import os
import uuid
from datetime import date

from utils import quotations as Q
from utils.quotation_pdf import FONT_DIR, _logo_bytes, _photo_bytes

FONT = "Public Sans"
GREEN_HEX, SHADE_HEX = "006400", "EEF4EA"

# Word checks the order of the settings inside a table, cell or paragraph and may call the file damaged if it is wrong,
# so new settings are put in front of the first one that must come after them (ECMA-376 order).
_AFTER = {
    'tblBorders': ('shd', 'tblLayout', 'tblCellMar', 'tblLook', 'tblCaption', 'tblDescription'),
    'tblLayout': ('tblCellMar', 'tblLook', 'tblCaption', 'tblDescription'),
    'tblCellMar': ('tblLook', 'tblCaption', 'tblDescription'),
    'tcBorders': ('shd', 'noWrap', 'tcMar', 'textDirection', 'tcFitText', 'vAlign', 'hideMark'),
    'shd': ('noWrap', 'tcMar', 'textDirection', 'tcFitText', 'vAlign', 'hideMark'),
    'pBdr': ('shd', 'tabs', 'suppressAutoHyphens', 'kinsoku', 'wordWrap', 'overflowPunct', 'topLinePunct',
             'autoSpaceDE', 'autoSpaceDN', 'bidi', 'adjustRightInd', 'snapToGrid', 'spacing', 'ind',
             'contextualSpacing', 'mirrorIndents', 'suppressOverlap', 'jc', 'textDirection', 'textAlignment',
             'textboxTightWrap', 'outlineLvl', 'divId', 'cnfStyle', 'rPr', 'sectPr', 'pPrChange'),
}
_SIDES = ('top', 'left', 'start', 'bottom', 'right', 'end', 'insideH', 'insideV')


def _put(parent, el):
    """Adds el to parent in the order Word expects (replacing one of the same kind)."""
    from docx.oxml.ns import qn
    name = el.tag.split('}')[1]
    old = parent.find(el.tag)
    if old is not None:
        parent.remove(old)
    for child in parent:
        if child.tag.split('}')[1] in _AFTER.get(name, ()):
            child.addprevious(el)
            return el
    parent.append(el)
    return el


def make_docx(doc, t=None):
    """doc: the quotation as saved (see quote_editor.collect). t: Quotations.template(). Returns .docx bytes."""
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    t = t or Q.template()
    site = t['_site']
    green = RGBColor.from_string(GREEN_HEX)
    computed, _problems = Q.compute(doc.get('lines'))
    extra, grand, grand_label = Q.totals(computed, doc.get('vat') or 'none')
    qno_line = f"{doc.get('ref_label') or t.get('ref_label') or 'Quotation No.:'} {doc.get('quotation_no') or ''}".strip()
    alr_line = f"Inquiry ref.: {doc['inquiry_ref']}" if doc.get('inquiry_ref') else ''
    bank_src = doc.get('bank') or t

    d = Document()
    # ---------------------------------------------------------------- page and default text
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(18)
    sec.top_margin, sec.bottom_margin = Mm(40), Mm(30)
    sec.header_distance, sec.footer_distance = Mm(10), Mm(6)
    WIDTH = 174                                          # mm between the margins

    def fonts(el):
        rpr = el.get_or_add_rPr()
        f = rpr.find(qn('w:rFonts'))
        if f is None:
            f = OxmlElement('w:rFonts')
            rpr.insert(0, f)
        for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
            f.set(qn(a), FONT)
        for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:cstheme', 'w:eastAsiaTheme'):
            f.attrib.pop(qn(a), None)

    normal = d.styles['Normal']
    fonts(normal.element)
    normal.font.size = Pt(9.5)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    pf = normal.paragraph_format
    pf.space_before, pf.space_after = Pt(0), Pt(0)
    pf.line_spacing = 1.08
    # every other style used by Word (e.g. a heading added later) also defaults to Public Sans
    rpr_default = d.styles.element.find(qn('w:docDefaults'))
    if rpr_default is not None:
        rpd = rpr_default.find(qn('w:rPrDefault'))
        if rpd is not None and rpd.find(qn('w:rPr')) is not None:
            rp = rpd.find(qn('w:rPr'))
            f = rp.find(qn('w:rFonts'))
            if f is None:
                f = OxmlElement('w:rFonts')
                rp.insert(0, f)
            for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
                f.set(qn(a), FONT)
            for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:cstheme', 'w:eastAsiaTheme'):
                f.attrib.pop(qn(a), None)

    def para(container, text='', bold=False, size=None, color=None, align=None, underline=False, after=0, before=0,
             keep=False):
        p = container.add_paragraph()
        if text:
            run(p, text, bold, size, color, underline)
        p.paragraph_format.space_after, p.paragraph_format.space_before = Pt(after), Pt(before)
        if align:
            p.alignment = align
        if keep:
            p.paragraph_format.keep_with_next = True
        return p

    def run(p, text, bold=False, size=None, color=None, underline=False):
        r = p.add_run(text)
        r.bold = bold or None
        r.underline = underline or None
        if size:
            r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
        return r

    def lines(p, text, bold=False):
        """Text with line breaks inside one paragraph."""
        prev = None
        for part in str(text or '').replace('\r\n', '\n').split('\n'):
            if prev is not None:
                prev.add_break()
            prev = run(p, part, bold)

    def tbl_props(table, borders=None, margins=(0, 0, 0, 0)):
        """Fixed column widths; borders: {'top': size in eighths of a point, ...} or None for none at all."""
        tblPr = table._tbl.tblPr
        b = OxmlElement('w:tblBorders')
        for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            e = OxmlElement(f'w:{side}')
            size = (borders or {}).get(side)
            e.set(qn('w:val'), 'single' if size else 'nil')
            if size:
                e.set(qn('w:sz'), str(size))
                e.set(qn('w:color'), '000000')
            b.append(e)
        _put(tblPr, b)
        layout = OxmlElement('w:tblLayout')
        layout.set(qn('w:type'), 'fixed')
        _put(tblPr, layout)
        mar = OxmlElement('w:tblCellMar')
        for side, v in zip(('top', 'left', 'bottom', 'right'), margins):
            e = OxmlElement(f'w:{side}')
            e.set(qn('w:w'), str(int(v * 20)))           # points -> twentieths
            e.set(qn('w:type'), 'dxa')
            mar.append(e)
        _put(tblPr, mar)

    def widths(table, mm_list):
        table.autofit = False
        grid = table._tbl.tblGrid
        for gc, w in zip(grid.findall(qn('w:gridCol')), mm_list):
            gc.set(qn('w:w'), str(int(w * 56.7)))
        for tr in table._tbl.tr_lst:
            col = 0
            for tc in tr.tc_lst:
                span = tc.grid_span
                tc.width = Mm(sum(mm_list[col:col + span]))
                col += span

    def cell_border(cell, **sides):
        tcPr = cell._tc.get_or_add_tcPr()
        old = tcPr.find(qn('w:tcBorders'))
        have = {e.tag.split('}')[1]: e.get(qn('w:sz')) for e in old} if old is not None else {}
        have.update({k: str(v) for k, v in sides.items()})
        b = OxmlElement('w:tcBorders')
        for side in _SIDES:
            if side in have:
                e = OxmlElement(f'w:{side}')
                e.set(qn('w:val'), 'single')
                e.set(qn('w:sz'), have[side])
                e.set(qn('w:color'), '000000')
                b.append(e)
        _put(tcPr, b)

    def shade(cell):
        tcPr = cell._tc.get_or_add_tcPr()
        s = OxmlElement('w:shd')
        s.set(qn('w:val'), 'clear')
        s.set(qn('w:color'), 'auto')
        s.set(qn('w:fill'), SHADE_HEX)
        _put(tcPr, s)

    def row_flags(row, header=False):
        trPr = row._tr.get_or_add_trPr()
        e = OxmlElement('w:cantSplit')
        trPr.append(e)
        if header:
            trPr.append(OxmlElement('w:tblHeader'))

    def first_para(cell):
        return cell.paragraphs[0]

    def field(p, code, size):
        """A Word field (PAGE or NUMPAGES): Word fills in the number."""
        for kind, text in (('begin', None), (None, f' {code} '), ('separate', None), (None, '1'), ('end', None)):
            r = p.add_run()
            r.font.size = Pt(size)
            if kind:
                fc = OxmlElement('w:fldChar')
                fc.set(qn('w:fldCharType'), kind)
                r._r.append(fc)
            elif text.strip() == code:
                it = OxmlElement('w:instrText')
                it.set(qn('xml:space'), 'preserve')
                it.text = text
                r._r.append(it)
            else:
                r.text = text

    # ---------------------------------------------------------------- header (every page)
    hdr = sec.header
    hdr.is_linked_to_previous = False
    ht = hdr.add_table(1, 2, Mm(WIDTH))
    tbl_props(ht)
    widths(ht, [90, WIDTH - 90])
    logo_p = first_para(ht.cell(0, 0))
    logo_p.add_run().add_picture(io.BytesIO(_logo_bytes()), width=Mm(62))
    rc = ht.cell(0, 1)
    p = first_para(rc)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(10)
    run(p, "SALES QUOTATION", True, 17, green)
    para(rc, qno_line, True, 10, align=WD_ALIGN_PARAGRAPH.RIGHT, before=2)
    if alr_line:
        para(rc, alr_line, size=9, align=WD_ALIGN_PARAGRAPH.RIGHT)
    if hdr.paragraphs and not hdr.paragraphs[0].text:      # the empty paragraph Word starts the header with
        hp = hdr.paragraphs[0]._p
        hp.getparent().remove(hp)
        hdr.add_paragraph()                                 # Word needs a paragraph after a table

    # ---------------------------------------------------------------- footer (every page)
    ftr = sec.footer
    ftr.is_linked_to_previous = False
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run(fp, "ALLURA Enterprise", True, 9, green)
    head = t.get('footer_head_office') or site.get('head_office')
    main = t.get('footer_main_office') or site.get('main_office')
    if head or main:
        op = para(ftr, align=WD_ALIGN_PARAGRAPH.CENTER, before=1)
        if head:
            run(op, "Head Office: ", True, 7, green)
            run(op, ' '.join(head.split()), size=7)
        if main:
            if head:
                run(op, "  |  ", True, 7)
            run(op, "Main Office: ", True, 7, green)
            run(op, ' '.join(main.split()), size=7)
    cp = para(ftr, align=WD_ALIGN_PARAGRAPH.CENTER, before=1)
    run(cp, "Contact Details: ", True, 7)
    for i, part in enumerate(x for x in (site.get('phone'), f"E-mail: {site['email']}" if site.get('email') else '',
                                         site.get('website')) if x):
        if i:
            run(cp, "  |  ", True, 7)
        run(cp, part, size=7)
    pp = para(ftr, align=WD_ALIGN_PARAGRAPH.RIGHT, before=2)
    run(pp, "Page ", size=9)
    field(pp, 'PAGE', 9)
    run(pp, " of ", size=9)
    field(pp, 'NUMPAGES', 9)

    # ---------------------------------------------------------------- letter
    body = d
    first = body.paragraphs[0] if body.paragraphs else body.add_paragraph()
    try:
        dt = date.fromisoformat(str(doc.get('date') or ''))
        run(first, f"{dt.strftime('%B')} {dt.day}, {dt.year}")
    except ValueError:
        pass
    first.paragraph_format.space_after = Pt(14)
    r = doc.get('recipient') or {}
    if r.get('name'):
        para(body, r['name'], True)
    for k in ('title', 'institution', 'address'):
        if (r.get(k) or '').strip():
            lines(para(body), r[k])
    body.paragraphs[-1].paragraph_format.space_after = Pt(14)
    if (doc.get('salutation') or '').strip():
        para(body, doc['salutation'], after=11)
    for chunk in str(doc.get('opening') or '').replace('\r\n', '\n').split('\n\n'):
        if chunk.strip():
            lines(para(body, after=10), chunk.strip())
    para(body, "OFFER SUMMARY:", True, 12, green, underline=True, before=10, after=7, keep=True)

    # ---------------------------------------------------------------- the offer table
    cw = [14, 82, 17, 28, 33]
    R, L, C = WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER
    table = body.add_table(rows=1, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_props(table, {'top': 6, 'left': 6, 'bottom': 6, 'right': 6, 'insideV': 5}, margins=(1.6, 4, 1.6, 4))
    for c, label in zip(table.rows[0].cells, ("Item", "Description", "Qty", "Unit Price", "Total Price")):
        p = first_para(c)
        p.alignment = C
        run(p, label, True, 9)
        shade(c)
        cell_border(c, bottom=6)
    row_flags(table.rows[0], header=True)

    def add_row(values, aligns=None, bold=(), size=9):
        row = table.add_row()
        row_flags(row)
        for i, v in enumerate(values):
            if v is None:
                continue
            p = first_para(row.cells[i])
            if aligns and aligns[i]:
                p.alignment = aligns[i]
            if isinstance(v, str):
                lines(p, v, i in bold)
                for rn in p.runs:
                    rn.font.size = Pt(size)
        return row

    for c in computed:
        q = '' if c['qty'] is None else (Q.qty_text(c['qty']) + (f" {c['unit']}" if c['unit'] else ''))
        lp = c['line_price'] if c['kind'] == 'item' else c['unit_price']
        title = "\n".join(x for x in [c['title']] + c['sub'] if x)
        item_rows = [add_row([f"{c['no']}." if c['no'] else '', title, q, Q.money(lp) if lp is not None else '',
                              f"Php {Q.money(c['total'])}" if c['total'] is not None else ''],
                             [L, L, L, R, R], bold=(0, 1, 2, 4))]
        data = _photo_bytes(c.get('photo'))
        if data:
            try:
                from PIL import Image as PILImage
                with PILImage.open(io.BytesIO(data)) as im:
                    iw, ih = im.size
                scale = min(50 / iw, 38 / ih)                 # mm per pixel, as in the PDF
                row = add_row(['', None, '', '', ''])
                first_para(row.cells[1]).add_run().add_picture(io.BytesIO(data), width=Mm(iw * scale))
                item_rows.append(row)
            except Exception as e:                            # an unreadable photo is left out, the line still prints
                print(f"[quotation_docx] photo skipped: {e}")
        for b in c['blocks']:
            if b[0] == 'gap':
                item_rows.append(add_row(['', '', '', '', '']))
            elif b[0] == 'head':
                item_rows.append(add_row(['', b[1], '', '', ''], bold=(1,)))
            else:
                row = add_row(['', None, '', Q.money(b[2]) if b[2] is not None else '', ''], [None, None, None, R, None])
                p = first_para(row.cells[1])
                p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Pt(14), Pt(-10)
                run(p, "•  ", size=9)
                run(p, str(b[1]), size=9)
                item_rows.append(row)
        # an item's rows stay on one page together (like the PDF), and a line closes the item
        for row in item_rows[:-1]:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
        for cell in item_rows[-1].cells:
            cell_border(cell, bottom=6)
            first_para(cell).paragraph_format.space_after = Pt(3)

    def total_row(label, amount, last=False):
        row = table.add_row()
        row_flags(row)
        merged = row.cells[0].merge(row.cells[3])
        p = first_para(merged)
        p.alignment = R
        run(p, label, last, 9)
        p2 = first_para(row.cells[4])
        p2.alignment = R
        run(p2, amount, last, 9)
        if last:
            for cell in (merged, row.cells[4]):
                shade(cell)
                cell_border(cell, top=6)

    for label, amount in extra:
        total_row(label, Q.money(amount))
    total_row(grand_label, f"Php {Q.money(grand)}", last=True)
    widths(table, cw)

    # ---------------------------------------------------------------- terms, bank, closing
    terms = doc.get('terms') or {}
    term_rows = [(label, terms[key]) for key, label in Q.TERMS if (terms.get(key) or '').strip()]
    b = bank_src
    bank = [x for x in (f"Bank Name: {b.get('bank_name')}" if b.get('bank_name') else '',
                        f"Account Name: {b.get('account_name')}" if b.get('account_name') else '',
                        f"{b.get('account_label') or 'Account No.'}: {b.get('account_number')}" if b.get('account_number') else '')
            if x]
    if bank:
        term_rows.append(("Bank Details", "\n".join(bank)))
    if term_rows:
        para(body, "Terms and Conditions:", True, 12, green, underline=True, before=22, after=8, keep=True)
        tt = body.add_table(rows=0, cols=2)
        tbl_props(tt, margins=(0, 0, 0, 0))
        for label, text in term_rows:
            row = tt.add_row()
            row_flags(row)
            run(first_para(row.cells[0]), f"{label}:", True)
            lines(first_para(row.cells[1]), text)
            for cell in row.cells:
                first_para(cell).paragraph_format.space_after = Pt(5)
        widths(tt, [42, WIDTH - 42])
    if (doc.get('closing') or '').strip():
        lines(para(body, before=12), doc['closing'])

    # ---------------------------------------------------------------- signatories (D18-05 lines, D18-06 images)
    sig = doc.get('signatories') or {}
    para(body, before=20, keep=True)
    from utils.quotations import signer_on
    ours = [(cap, who) for cap, who in (("Prepared by,", 'prepared'), ("Checked by,", 'checked')) if signer_on(doc, who)]
    st = body.add_table(rows=2 if len(ours) > 1 else 1, cols=4)     # D19-02: only the signatories switched on
    tbl_props(st)
    SIG_W = 64

    def block(cell, caption, who, caption_bold=False):
        p = first_para(cell)
        run(p, caption, caption_bold)
        p.paragraph_format.keep_with_next = True
        person = (sig.get(who) or {}) if who else {}       # D19-01: who=None, the client's blank block
        # the room to sign: one line of fixed height (18 mm image + a little), with the signature line under it
        sp = para(cell, keep=True)
        sp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        sp.paragraph_format.line_spacing = Mm(20)
        img = None
        if person.get('image_id'):
            try:
                from utils import signatures
                row = signatures.get(person['image_id'])
                img = bytes(row['data']) if row else None
            except Exception:
                img = None
        if img:
            try:
                from PIL import Image as PILImage
                with PILImage.open(io.BytesIO(img)) as im:
                    iw, ih = im.size
                scale = min(18 / ih, (SIG_W - 4) / iw)
                sp.paragraph_format.left_indent = Mm(2)
                sp.add_run().add_picture(io.BytesIO(img), width=Mm(iw * scale), height=Mm(ih * scale))
            except Exception:
                pass
        pPr = sp._p.get_or_add_pPr()
        pb = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:space', '1'), ('w:color', '000000')):
            bottom.set(qn(k), v)
        pb.append(bottom)
        _put(pPr, pb)
        name = (person.get('name') or '').strip()
        para(cell, name or "Signature Over Printed Name/Date", True, before=3, after=6, keep=True)
        dt = cell.add_table(rows=1, cols=2)
        tbl_props(dt)
        dp = first_para(dt.cell(0, 0))
        run(dp, "Designation:", True)
        tp = first_para(dt.cell(0, 1))
        run(tp, (person.get('title') or '').strip()[:60] or ' ')
        tp.paragraph_format.left_indent = Mm(1)
        cell_border(dt.cell(0, 1), bottom=6)
        widths(dt, [24, SIG_W - 24])
        para(cell, after=0).paragraph_format.space_before = Pt(18)     # room under the block

    if ours:
        block(st.cell(0, 0), *ours[0])
    block(st.cell(0, 2), "Reviewed and recommended by:", None, True)    # D19-01: filled in and signed by the client
    if len(ours) > 1:
        block(st.cell(1, 0), *ours[1])
    for row in st.rows:
        row_flags(row)
    widths(st, [SIG_W, 23, SIG_W, 23])

    # ---------------------------------------------------------------- properties and fonts
    cp_ = d.core_properties
    cp_.title = f"Sales Quotation {doc.get('quotation_no') or ''}".strip()
    cp_.author = site.get('company_name') or "Allura Enterprise"
    cp_.comments = ''
    _embed_fonts(d)

    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def record_download(row, email):
    """D18-07: a line in the inquiry's history, e.g. "downloaded quotation 2026-070 as Word (.docx)"."""
    from database.db_handler import add_inquiry_message, get_account_by_email
    acc = get_account_by_email(email) if email else None
    add_inquiry_message(row['inquiry_id'], 'event', f"downloaded quotation {row['quotation_no']} as Word (.docx)",
                        author=(acc or {}).get('name') or email or 'Admin', author_email=email)


def _embed_fonts(d):
    """Puts Public Sans Regular and Bold inside the .docx (Word's "embed fonts"), so the file shows Public Sans on a
    computer that doesn't have it. Word stores embedded fonts lightly scrambled with a key (ECMA-376 §17.8.1)."""
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml import parse_xml
    from docx.oxml.ns import qn

    pkg = d.part.package
    ft = next((p for p in pkg.iter_parts() if p.partname == '/word/fontTable.xml'), None)
    if ft is None:
        return
    root = parse_xml(ft.blob)
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    font = None
    for f in root.findall(qn('w:font')):
        if f.get(qn('w:name')) == FONT:
            font = f
    if font is None:
        font = root.makeelement(qn('w:font'), {qn('w:name'): FONT})
        root.append(font)
    for tag, fname in (('w:embedRegular', 'PublicSans-Regular.ttf'), ('w:embedBold', 'PublicSans-Bold.ttf')):
        with open(os.path.join(FONT_DIR, fname), 'rb') as fh:
            data = bytearray(fh.read())
        key = '{' + str(uuid.uuid4()).upper() + '}'
        hexs = key.strip('{}').replace('-', '')
        kb = bytes(int(hexs[i:i + 2], 16) for i in range(30, -2, -2))
        for i in range(32):
            data[i] ^= kb[i % 16]
        part = Part(PackURI(f"/word/fonts/{fname.replace('.ttf', '.odttf')}"),
                    'application/vnd.openxmlformats-officedocument.obfuscatedFont', bytes(data), pkg)
        rid = ft.relate_to(part, RT.FONT)
        e = root.makeelement(qn(tag), {'{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id': rid,
                                       qn('w:fontKey'): key})
        font.append(e)
    from lxml import etree
    ft._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    settings = d.settings.element
    if settings.find(qn('w:embedTrueTypeFonts')) is None:
        e = settings.makeelement(qn('w:embedTrueTypeFonts'), {})
        before = ('writeProtection', 'view', 'zoom', 'removePersonalInformation', 'removeDateAndTime',
                  'doNotDisplayPageBoundaries', 'displayBackgroundShape', 'printPostScriptOverText',
                  'printFractionalCharacterWidth', 'printFormsData')
        last = None
        for child in settings:
            if child.tag.split('}')[1] in before:
                last = child
        if last is not None:
            last.addnext(e)
        else:
            settings.insert(0, e)
    del W
