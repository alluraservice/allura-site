"""
Icons bank (C-13): every icon the site can use, and safe SVG uploads.

Icon keys (stored on categories / modalities, see C-09):
    "file:<name>"   an icon in assets/icons/<name>.svg (the Allura Icon Set and the new UI / modality icons)
    "upload:<id>"   an SVG uploaded in Admin › Icons bank, stored in the uploaded_icons table (Render wipes the
                    project folder on deploy) and served at /icons/<id>.svg by pages/admin/icons_bank.py

Uploads are cleaned before they are stored: only drawing elements and attributes are kept (no scripts, event
handlers, links, external images, <foreignObject>, styles with url(), DOCTYPE or ENTITY declarations), the size
is capped at MAX_SVG_BYTES, and the result is re-serialised. Icons are shown with a CSS mask in the brand colour,
so any colours inside an uploaded SVG don't matter.
"""
import os
import re
import xml.etree.ElementTree as ET

ICON_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'assets', 'icons'))
MAX_SVG_BYTES = 200 * 1024

# Groups for the filter in the Icons bank
UI_ICONS = {
    'archive', 'arrow_left', 'arrow_right', 'bell', 'book', 'calendar', 'caption', 'check', 'chevron_down', 'close',
    'copy', 'download', 'edit', 'external_link', 'eye', 'file_text', 'filter', 'folder', 'grid', 'headset', 'home',
    'icons_bank', 'image', 'info', 'key', 'link', 'list', 'logout', 'megaphone', 'note', 'palette', 'plus', 'print',
    'reply', 'restore', 'save', 'send', 'settings', 'share', 'star', 'tag', 'trash', 'undo', 'upload', 'user_plus',
    # site navigation and contact icons from the original set
    'accounts', 'allubot1', 'allubot2', 'analytics', 'call', 'contact_us', 'email', 'facebook', 'inquiries', 'items',
    'linkedin', 'menu', 'my_account', 'office', 'quote', 'search', 'website_globe',
}
GROUPS = [('catalog', "Catalog"), ('buttons', "Buttons"), ('uploaded', "Uploaded")]


NAMES = {'mri': "MRI", 'ct_scan': "CT scan", 'x-ray': "X-ray", 'c-arm': "C-arm", 'allubot1': "Allura Bot",
         'allubot2': "Allura Bot (round)", 'product_icon': "Products", 'service_icon': "Services",
         'website_globe': "Website", 'my_account': "My account", 'user_plus': "Add person",
         'external_link': "Open in new tab", 'icons_bank': "Icons bank"}


def nice_name(name):
    return NAMES.get(name) or name.replace('_', ' ').replace('-', ' ').strip().capitalize()


def file_icons():
    """Icons in assets/icons as [{'key', 'name', 'group', 'src'}], catalog first."""
    out = []
    for f in sorted(os.listdir(ICON_DIR)):
        if f.endswith('.svg'):
            name = f[:-4]
            out.append({'key': f'file:{name}', 'name': nice_name(name),
                        'group': 'buttons' if name in UI_ICONS else 'catalog', 'src': f'/assets/icons/{f}'})
    return sorted(out, key=lambda i: (i['group'] != 'catalog', i['name']))


def icon_src(key, default='/assets/icons/product_icon.svg'):
    """URL of an icon key ("file:mri", "upload:3"); default when empty or unknown."""
    key = (key or '').strip()
    if key.startswith('file:'):
        name = os.path.basename(key[5:])
        if os.path.isfile(os.path.join(ICON_DIR, name + '.svg')):
            return f'/assets/icons/{name}.svg'
    elif key.startswith('upload:') and key[7:].isdigit():
        return f'/icons/{int(key[7:])}.svg'
    return default


# ---------------------------------------------------------------- SVG cleaning
SVG_NS = 'http://www.w3.org/2000/svg'
ALLOWED_TAGS = {'svg', 'g', 'path', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'rect', 'title', 'desc',
                'defs', 'clipPath', 'mask', 'linearGradient', 'radialGradient', 'stop'}
ALLOWED_ATTRS = {
    'viewBox', 'width', 'height', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'd', 'points',
    'fill', 'fill-rule', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin',
    'stroke-miterlimit', 'stroke-dasharray', 'stroke-dashoffset', 'stroke-opacity', 'opacity', 'transform',
    'id', 'clip-path', 'clip-rule', 'mask', 'offset', 'stop-color', 'stop-opacity', 'gradientUnits',
    'gradientTransform', 'preserveAspectRatio', 'version',
}
URL_REF = re.compile(r'^\s*url\(\s*#[A-Za-z0-9_\-:.]+\s*\)\s*$')   # only references inside the same SVG


def clean_svg(data):
    """Returns a safe SVG string, or raises ValueError with a message for the admin."""
    if isinstance(data, bytes):
        if len(data) > MAX_SVG_BYTES:
            raise ValueError(f"The file is {len(data) // 1024} KB; the limit is {MAX_SVG_BYTES // 1024} KB.")
        try:
            data = data.decode('utf-8-sig')
        except UnicodeDecodeError:
            raise ValueError("That file isn't a text SVG.")
    if re.search(r'<!DOCTYPE|<!ENTITY', data, re.I):
        raise ValueError("SVGs with DOCTYPE or ENTITY declarations aren't accepted. Export a plain SVG and try again.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        raise ValueError("That file isn't a valid SVG.")

    def local(tag):
        return tag.split('}', 1)[1] if tag.startswith('{') else tag

    if local(root.tag) != 'svg':
        raise ValueError("That file isn't an SVG (the top element must be <svg>).")

    def scrub(el):
        for child in list(el):
            if not isinstance(child.tag, str) or local(child.tag) not in ALLOWED_TAGS:
                el.remove(child)                      # scripts, foreignObject, image, use, a, style, …
                continue
            scrub(child)
        for attr in list(el.attrib):
            name = local(attr)
            value = el.attrib[attr]
            if name not in ALLOWED_ATTRS or 'url(' in value and not URL_REF.match(value):
                del el.attrib[attr]                   # on*, href / xlink:href, style, external url(…)
            elif name != attr:                        # namespaced attribute with an allowed local name
                del el.attrib[attr]
                el.set(name, value)
        el.tag = '{%s}%s' % (SVG_NS, local(el.tag))

    scrub(root)
    if 'viewBox' not in root.attrib:
        w, h = root.attrib.get('width', '24'), root.attrib.get('height', '24')
        w, h = re.sub(r'[^0-9.]', '', w) or '24', re.sub(r'[^0-9.]', '', h) or '24'
        root.set('viewBox', f'0 0 {w} {h}')
    if not any(local(c.tag) not in ('title', 'desc', 'defs') for c in root.iter() if c is not root):
        raise ValueError("The SVG has nothing to draw.")
    ET.register_namespace('', SVG_NS)
    return ET.tostring(root, encoding='unicode')
