"""
Draws the SOP flowcharts (draw.io files from the Google Drive export, sops_and_manual/flowcharts/*.drawio) as SVG,
so they stay sharp at any size and when printed. Used by scripts/build_guides.py; no draw.io, browser or internet
needed.

    python scripts/flowchart_svg.py <file.drawio> > out.svg        (to try one by hand)

Only what these flowcharts use is supported: text, rounded boxes, ellipses, diamonds (rhombus) and the "document"
shape, joined by right-angled arrows that leave and enter at the middle of a side (exitX/exitY, entryX/entryY).
If a new flowchart uses something else (a bend placed by hand, another shape), draw it in draw.io and export
it as SVG instead.
"""
import html
import re
import sys
import xml.etree.ElementTree as ET

FONT = "'Helvetica Neue', Helvetica, Arial, sans-serif"
CHAR_W = 0.5           # average character width as a share of the font size (for wrapping long lines)
BOLD_W = 0.55
LINE_H = 1.25


def _style(s):
    out = {}
    for part in (s or '').split(';'):
        if not part:
            continue
        k, _, v = part.partition('=')
        out[k] = v if _ else '1'
    return out


def _lines(value, width, size, wrap, bold=False):
    """Label text as lines: <br> starts a new line; other HTML tags are dropped; long lines wrap to the width."""
    text = re.sub(r'<br\s*/?>', '\n', value or '', flags=re.I)
    text = html.unescape(re.sub(r'<[^>]+>', '', text)).replace('AlluBot', 'Allura Bot')
    out = []
    max_chars = max(4, int((width - 8) / (size * (BOLD_W if bold else CHAR_W)))) if wrap and width else 10 ** 6
    for raw in text.split('\n'):
        words, line = raw.split(' '), ''
        for w in words:
            if line and len(line) + 1 + len(w) > max_chars:
                out.append(line)
                line = w
            else:
                line = f"{line} {w}" if line else w
        out.append(line)
    return out


def _text(lines, cx, cy, size, color, bold, anchor='middle'):
    first = cy - (len(lines) - 1) * size * LINE_H / 2
    spans = ''.join(f'<tspan x="{cx:.1f}" y="{first + i * size * LINE_H:.1f}">{html.escape(t)}</tspan>'
                    for i, t in enumerate(lines))
    weight = ' font-weight="700"' if bold else ''
    return (f'<text font-family="{FONT}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'dominant-baseline="central"{weight}>{spans}</text>')


def _vertex(c, st, g):
    x, y, w, h = (float(g.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
    fill = st.get('fillColor', 'none')
    fill = 'none' if fill in ('none', '') else fill
    stroke = st.get('strokeColor', 'none')
    stroke = 'none' if stroke in ('none', '') else stroke
    sw = float(st.get('strokeWidth', 1))
    dash = ' stroke-dasharray="5 4"' if st.get('dashed') == '1' else ''
    paint = f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}'
    out = []
    if 'ellipse' in st:
        out.append(f'<ellipse cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" rx="{w / 2:.1f}" ry="{h / 2:.1f}" {paint}/>')
    elif 'rhombus' in st:
        out.append(f'<polygon points="{x + w / 2:.1f},{y:.1f} {x + w:.1f},{y + h / 2:.1f} {x + w / 2:.1f},{y + h:.1f} '
                   f'{x:.1f},{y + h / 2:.1f}" {paint}/>')
    elif st.get('shape') == 'document':
        dy = h * 0.15
        out.append(f'<path d="M{x:.1f},{y:.1f} H{x + w:.1f} V{y + h - dy:.1f} Q{x + w * .75:.1f},{y + h - 2 * dy:.1f} '
                   f'{x + w / 2:.1f},{y + h - dy:.1f} Q{x + w * .25:.1f},{y + h:.1f} {x:.1f},{y + h - dy:.1f} Z" {paint}/>')
    elif fill != 'none' or stroke != 'none':
        r = min(w, h) * float(st.get('arcSize', 15)) / 100 if st.get('rounded') == '1' else 0
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:.1f}" {paint}/>')

    value = c.get('value') or ''
    if value.strip():
        size = float(st.get('fontSize', 12))
        bold = int(st.get('fontStyle', 0) or 0) & 1
        color = st.get('fontColor', '#000000')
        wrap = st.get('whiteSpace') == 'wrap'
        # Diamonds and ovals have less room for text than their box; text that doesn't fit is made a little smaller
        room_w = w * (0.7 if 'rhombus' in st else 0.86 if 'ellipse' in st else 1)
        room_h = h * (0.72 if 'rhombus' in st or 'ellipse' in st else 0.9)
        lines = _lines(value, room_w, size, wrap, bold)
        while size > 9 and wrap and len(lines) * size * LINE_H > room_h:
            size -= 0.5
            lines = _lines(value, room_w, size, wrap, bold)
        ty = y + h / 2 - (h * 0.07 if st.get('shape') == 'document' else 0)
        if st.get('align') == 'left':
            out.append(_text(lines, x + 2, ty, size, color, bold, 'start'))
        else:
            out.append(_text(lines, x + w / 2, ty, size, color, bold))
    return out


def _side(x, y, w, h, fx, fy):
    """The point on a box at (fx, fy) and the direction pointing out of the box from there."""
    px, py = x + w * fx, y + h * fy
    if fy == 0:
        d = (0, -1)
    elif fy == 1:
        d = (0, 1)
    elif fx == 0:
        d = (-1, 0)
    else:
        d = (1, 0)
    return (px, py), d


def _route(s, ds, e, de):
    """Right-angled path from s (leaving in direction ds) to e (arriving from direction de, pointing out of e)."""
    gap = 24
    a = (s[0] + ds[0] * gap, s[1] + ds[1] * gap)
    b = (e[0] + de[0] * gap, e[1] + de[1] * gap)
    vs, ve = ds[0] == 0, de[0] == 0
    if vs and ve:
        if ds[1] != de[1]:                                   # e.g. bottom -> top: down, across, down
            my = (s[1] + e[1]) / 2
            mid = [(s[0], my), (e[0], my)]
        else:                                                # same side: out, across, back
            yy = max(a[1], b[1]) if ds[1] > 0 else min(a[1], b[1])
            mid = [(s[0], yy), (e[0], yy)]
    elif not vs and not ve:
        if ds[0] != de[0]:                                   # right -> left: across, down, across
            mx = (s[0] + e[0]) / 2
            mid = [(mx, s[1]), (mx, e[1])]
        else:                                                # same side (e.g. both on the right): out, down, back
            xx = max(a[0], b[0]) if ds[0] > 0 else min(a[0], b[0])
            mid = [(xx, s[1]), (xx, e[1])]
    else:                                                    # one bend
        mid = [(s[0], e[1])] if vs else [(e[0], s[1])]
    pts = [s] + mid + [e]
    clean = [pts[0]]
    for p in pts[1:]:                                        # drop repeated and in-line points
        if abs(p[0] - clean[-1][0]) < .5 and abs(p[1] - clean[-1][1]) < .5:
            continue
        if len(clean) >= 2 and ((abs(clean[-2][0] - clean[-1][0]) < .5 and abs(clean[-1][0] - p[0]) < .5) or
                                (abs(clean[-2][1] - clean[-1][1]) < .5 and abs(clean[-1][1] - p[1]) < .5)):
            clean[-1] = p
            continue
        clean.append(p)
    return clean


def _midpoint(pts):
    segs = [(p, q, abs(q[0] - p[0]) + abs(q[1] - p[1])) for p, q in zip(pts, pts[1:])]
    half = sum(s[2] for s in segs) / 2
    for p, q, n in segs:
        if half <= n and n:
            t = half / n
            return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        half -= n
    return pts[-1]


def drawio_to_svg(xml_text):
    root = ET.fromstring(xml_text)
    cells = list(root.iter('mxCell'))
    boxes, shapes, edges = {}, [], []
    W = H = 0
    for c in cells:
        g = c.find('mxGeometry')
        if c.get('vertex') == '1' and g is not None:
            x, y, w, h = (float(g.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
            boxes[c.get('id')] = (x, y, w, h)
            st = _style(c.get('style'))
            if 'text' in st and st.get('fillColor', 'none') in ('none', ''):     # e.g. the title: as wide as its text
                size = float(st.get('fontSize', 12))
                w = min(w, max([len(t) for t in _lines(c.get('value'), 0, size, False)] + [0]) * size * BOLD_W + 6)
            W, H = max(W, x + w), max(H, y + h)
            shapes.extend(_vertex(c, _style(c.get('style')), g))
    for c in cells:
        if c.get('edge') != '1' or c.get('source') not in boxes or c.get('target') not in boxes:
            continue
        st = _style(c.get('style'))
        s, ds = _side(*boxes[c.get('source')], float(st.get('exitX', .5)), float(st.get('exitY', 1)))
        e, de = _side(*boxes[c.get('target')], float(st.get('entryX', .5)), float(st.get('entryY', 0)))
        pts = _route(s, ds, e, de)
        for px, py in pts:
            W, H = max(W, px), max(H, py)
        color = st.get('strokeColor', '#000000')
        sw = float(st.get('strokeWidth', 1))
        d = ' '.join(f"{'M' if i == 0 else 'L'}{px:.1f},{py:.1f}" for i, (px, py) in enumerate(pts))
        edges.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round" '
                     f'marker-end="url(#arrow)"/>')
        if (c.get('value') or '').strip():
            size = float(st.get('fontSize', 11))
            lines = _lines(c.get('value'), 0, size, False)
            mx, my = _midpoint(pts)
            tw = max(len(t) for t in lines) * size * CHAR_W + 8
            th = len(lines) * size * LINE_H + 4
            edges.append(f'<rect x="{mx - tw / 2:.1f}" y="{my - th / 2:.1f}" width="{tw:.1f}" height="{th:.1f}" '
                         f'fill="{st.get("labelBackgroundColor", "#FFFFFF")}"/>')
            edges.append(_text(lines, mx, my, size, st.get('fontColor', color), int(st.get('fontStyle', 0) or 0) & 1))
    W, H = int(W + 20), int(H + 20)
    arrow = ('<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#084008"/></marker></defs>')
    # Shapes are drawn first and arrows on top, as in draw.io's default for these files
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img">{arrow}<rect width="{W}" height="{H}" fill="#FFFFFF"/>' + ''.join(shapes) + ''.join(edges) + '</svg>')


if __name__ == '__main__':
    sys.stdout.write(drawio_to_svg(open(sys.argv[1], encoding='utf-8').read()))
