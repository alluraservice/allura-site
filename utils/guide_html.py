"""
The word-processor guide editor (Admin › Guides › Edit, Dec 8 feedback) works on formatted text in the browser,
while the guides are stored as Markdown (utils/admin_docs.py). This converts between the two:

    md_to_html(md)    the guide as HTML, to load into the editor
    html_to_md(html)  what the editor holds, back to Markdown, when the guide is saved

Only what the guides use is kept: headings, paragraphs, bold, italic, links, pictures, bullet and numbered lists,
tables, quotes, code and lines. Anything else (fonts, colours, spans and styles pasted from Word or Google Docs)
is dropped and its text kept, so a pasted page comes in clean. Pasted pictures (data: links) are dropped: pictures
are added with the Picture button, which stores them in uploaded_images.
"""
import html as html_lib
import re
from html.parser import HTMLParser

import mistune

_render = mistune.create_markdown(escape=True, plugins=['table', 'strikethrough'])

VOID = {'br', 'img', 'hr', 'input', 'meta', 'link', 'col', 'wbr'}
BLOCK = {'p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'table', 'thead', 'tbody', 'tfoot', 'tr',
         'th', 'td', 'blockquote', 'pre', 'hr', 'section', 'article', 'figure', 'figcaption', 'header', 'footer'}
SKIP = {'script', 'style', 'head', 'title', 'meta', 'colgroup', 'col', 'button', 'input', 'select', 'textarea', 'svg'}


def md_to_html(md):
    return _render(md or '')


# ---------------------------------------------------------------------------------------------- HTML tree
class _Node:
    __slots__ = ('tag', 'attrs', 'children', 'parent')

    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.children, self.parent = tag, dict(attrs or {}), [], parent


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = _Node('root')

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(_Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def _style(node):
    return (node.attrs.get('style') or '').replace(' ', '').lower()


# ---------------------------------------------------------------------------------------------- inline text
def _escape(text):
    text = text.replace('\\', '\\\\').replace('*', '\\*').replace('`', '\\`').replace('<', '&lt;')
    return re.sub(r'([\[\]])', r'\\\1', text)


def _wrap(mark, inner):
    """'**' + 'bold' + '**', keeping spaces outside the marks (Markdown needs that)."""
    if not inner.strip():
        return inner
    lead, core, trail = re.match(r'^(\s*)(.*?)(\s*)$', inner, re.S).groups()
    return f"{lead}{mark}{core}{mark}{trail}"


def _inline(nodes, in_table=False):
    out = []
    for n in nodes:
        if isinstance(n, str):
            out.append(_escape(re.sub(r'\s+', ' ', n)))
            continue
        t, st = n.tag, _style(n)
        if t in SKIP:
            continue
        if t == 'br':
            out.append(' ' if in_table else '\\\n')
        elif t == 'img':
            src = (n.attrs.get('src') or '').strip()
            if src and not src.startswith('data:'):
                alt = re.sub(r'[\[\]\n]+', ' ', n.attrs.get('alt') or '').strip()
                out.append(f"![{alt}]({src.replace(' ', '%20')})")
        elif t == 'a':
            text = _inline(n.children, in_table).strip()
            href = (n.attrs.get('href') or '').strip()
            out.append(f"[{text}]({href.replace(' ', '%20')})" if href and text else text)
        elif t == 'code' and (n.parent is None or n.parent.tag != 'pre'):
            code = ''.join(_text(n))
            out.append(f"`{code}`" if code else '')
        elif (t in ('strong', 'b') and 'font-weight:normal' not in st and 'font-weight:400' not in st) \
                or re.search(r'font-weight:(bold|[6-9]00)', st):
            inner = _inline(n.children, in_table)
            out.append(_wrap('**', inner) if '**' not in inner else inner)
        elif t in ('em', 'i') or 'font-style:italic' in st:
            inner = _inline(n.children, in_table)
            out.append(_wrap('*', inner) if not re.search(r'(?<!\*)\*(?!\*)', inner) else inner)
        elif t in ('del', 's', 'strike'):
            out.append(_wrap('~~', _inline(n.children, in_table)))
        elif t in BLOCK:
            out.append(' ' + _inline(n.children, in_table) + ' ')
        else:                                    # span, u, font, mark, sup…: keep the text
            out.append(_inline(n.children, in_table))
    return ''.join(out)


def _text(node):
    out = []
    for c in node.children:
        out.append(c if isinstance(c, str) else ''.join(_text(c)))
    return out


def _line_start(text):
    """A paragraph that would otherwise turn into a list, heading or quote keeps its look."""
    text = re.sub(r'^(\d+)([.)])(\s)', r'\1\\\2\3', text)
    return re.sub(r'^([-+#>]|={3,}|-{3,})(\s|$)', r'\\\1\2', text)


# ---------------------------------------------------------------------------------------------- blocks
def _clean_inline(s):
    s = re.sub(r'[ \t]+', ' ', s)
    s = re.sub(r' ?\\\n ?', '\\\n', s).strip()
    s = re.sub(r'^(\\\n)+|(\\\n)+$', '', s)          # no empty line break at the start or end of a paragraph
    return s.strip().rstrip('\\').strip()


def _blocks(nodes, depth=0):
    """Markdown blocks (strings) for a list of nodes; loose text and inline tags between blocks become paragraphs."""
    blocks, run = [], []

    def flush():
        if run:
            text = _clean_inline(_inline(run))
            if text:
                blocks.append(_line_start(text))
            run.clear()

    for n in nodes:
        if not isinstance(n, str) and n.tag not in BLOCK and n.tag not in SKIP and _has_block(n):
            flush()                              # e.g. Google Docs wraps a whole paste in <b style="font-weight:normal">
            blocks.extend(_blocks(n.children, depth))
            continue
        if isinstance(n, str) or n.tag not in BLOCK | {'img'} or n.tag in SKIP:
            if not (not isinstance(n, str) and n.tag in SKIP):
                run.append(n)
            continue
        if n.tag == 'img':
            run.append(n)
            continue
        flush()
        t = n.tag
        if t in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            text = _clean_inline(_inline(n.children)).replace('\\\n', ' ')
            if text:
                blocks.append('#' * min(4, int(t[1])) + ' ' + text)
        elif t in ('p', 'figcaption') and _has_block(n):   # e.g. a list the browser put inside a paragraph
            blocks.extend(_blocks(n.children, depth))
        elif t in ('p', 'figcaption'):
            text = _clean_inline(_inline(n.children))
            if text:
                blocks.append(_line_start(text))
        elif t in ('div', 'section', 'article', 'figure', 'header', 'footer'):
            blocks.extend(_blocks(n.children, depth))
        elif t in ('ul', 'ol'):
            md = _list(n, 0)
            if md.strip():
                blocks.append(md)
        elif t == 'li':                          # a stray item outside a list
            blocks.append(_list(_wrap_list(n), 0))
        elif t == 'table':
            md = _table(n)
            if md:
                blocks.append(md)
        elif t == 'blockquote':
            inner = '\n\n'.join(_blocks(n.children, depth))
            if inner.strip():
                blocks.append('\n'.join('> ' + ln if ln else '>' for ln in inner.split('\n')))
        elif t == 'pre':
            code = ''.join(_text(n)).rstrip('\n')
            blocks.append(f"```\n{code}\n```")
        elif t == 'hr':
            blocks.append('---')
        else:                                    # tr / td / th outside a table
            blocks.extend(_blocks(n.children, depth))
    flush()
    return blocks


def _has_block(node):
    return any(not isinstance(c, str) and (c.tag in BLOCK or _has_block(c)) for c in node.children)


def _wrap_list(li):
    ul = _Node('ul')
    ul.children = [li]
    return ul


def _list(node, indent):
    ordered = node.tag == 'ol'
    try:
        num = int(node.attrs.get('start') or 1)
    except ValueError:
        num = 1
    lines = []
    for li in [c for c in node.children if not isinstance(c, str) and c.tag == 'li']:
        marker = f"{num}. " if ordered else "- "
        num += 1
        pad = ' ' * (indent + len(marker))
        inline, nested, paras = [], [], []
        for c in li.children:
            if not isinstance(c, str) and c.tag in ('ul', 'ol'):
                nested.append(_list(c, indent + len(marker)))
            elif not isinstance(c, str) and c.tag in ('p', 'div') and not any(
                    not isinstance(g, str) and g.tag in ('ul', 'ol') for g in c.children):
                paras.append(_clean_inline(_inline(c.children)))
            elif not isinstance(c, str) and c.tag in ('p', 'div'):
                for g in c.children:
                    if not isinstance(g, str) and g.tag in ('ul', 'ol'):
                        nested.append(_list(g, indent + len(marker)))
                    else:
                        inline.append(g)
            else:
                inline.append(c)
        first = _clean_inline(_inline(inline))
        texts = [t for t in ([first] if first else []) + paras if t]
        body = ('\n' + pad).join(t.replace('\\\n', '\\\n' + pad) for t in texts) or ''
        lines.append(' ' * indent + marker + _line_start(body) if body else ' ' * indent + marker.rstrip())
        lines.extend(nested)
    return '\n'.join(lines)


def _table(node):
    rows = []

    def collect(n):
        for c in n.children:
            if isinstance(c, str):
                continue
            if c.tag == 'tr':
                rows.append([x for x in c.children if not isinstance(x, str) and x.tag in ('td', 'th')])
            elif c.tag in ('thead', 'tbody', 'tfoot'):
                collect(c)
    collect(node)
    rows = [r for r in rows if r]
    if not rows:
        return ''
    cols = max(len(r) for r in rows)

    def cell(c):
        text = _clean_inline(_inline(c.children, in_table=True)).replace('\\\n', ' ')
        return text.replace('|', '\\|') or ' '
    lines = []
    for i, r in enumerate(rows):
        cells = [cell(c) for c in r] + [' '] * (cols - len(r))
        lines.append('| ' + ' | '.join(cells) + ' |')
        if i == 0:
            lines.append('|' + '|'.join(['---'] * cols) + '|')
    return '\n'.join(lines)


def html_to_md(html):
    tree = _Tree()
    tree.feed(html or '')
    tree.close()
    md = '\n\n'.join(b for b in _blocks(tree.root.children) if b.strip())
    return re.sub(r'\n{3,}', '\n\n', md).strip() + '\n'
