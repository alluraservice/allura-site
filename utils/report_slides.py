"""
Presentation slides for Reports & Analytics (Dec 8 item 10): a .pptx built with python-pptx.

One title slide, then one slide per report section the user chose (pages/admin/analytics.py decides which and
calls the helpers below). Charts are real PowerPoint charts (not pictures), so they stay sharp and can be edited
in PowerPoint or Google Slides; nothing heavy (no headless browser) is needed on the server.
Colours and font follow docs/BRAND_RULES.md: Allura Green #006400 / Dark Green #084008, Public Sans (PowerPoint uses
a similar font on a computer that doesn't have it), the Allura logo on every slide.

To add a slide for a new report section: give the section a `slide` function in analytics.py that calls
deck.section_slide(...) and one of add_figures / add_bullets / add_line_chart / add_doughnut / add_bar / add_table.
"""
import io
import os

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

GREEN, DARK, LIGHT = RGBColor(0x00, 0x64, 0x00), RGBColor(0x08, 0x40, 0x08), RGBColor(0xE8, 0xF1, 0xDC)
INK, MUTED, LINE, WHITE = RGBColor(0x1F, 0x2E, 0x1F), RGBColor(0x66, 0x76, 0x6A), RGBColor(0xE2, 0xE9, 0xD8), RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Public Sans"
LOGO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'assets', 'logos', 'alluralogo1.png'))
W, H = Inches(13.333), Inches(7.5)                 # 16:9
MARGIN = Inches(0.6)


def _rgb(hex_colour):
    h = hex_colour.lstrip('#')
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _text(frame, text, size=14, bold=False, color=INK, align=None, first=True):
    p = frame.paragraphs[0] if first else frame.add_paragraph()
    run = p.add_run()
    run.text = str(text)
    run.font.name, run.font.size, run.font.bold, run.font.color.rgb = FONT, Pt(size), bold, color
    if align is not None:
        p.alignment = align
    return p


def _box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def _style_chart(chart, legend=True):
    chart.font.name, chart.font.size, chart.font.color.rgb = FONT, Pt(12), INK
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size, chart.legend.font.name = Pt(12), FONT


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = W, H
        self.blank = self.prs.slide_layouts[6]
        self.count = 0

    # ------------------------------------------------------------------ slides
    def title_slide(self, title, lines):
        s = self.prs.slides.add_slide(self.blank)
        band = _box(s, 0, 0, W, Inches(0.42), DARK)
        band.fill.gradient()
        band.fill.gradient_angle = 0
        band.fill.gradient_stops[0].color.rgb, band.fill.gradient_stops[1].color.rgb = DARK, GREEN
        if os.path.isfile(LOGO):
            s.shapes.add_picture(LOGO, MARGIN, Inches(1.4), height=Inches(1.0))
        tb = s.shapes.add_textbox(MARGIN, Inches(2.9), W - 2 * MARGIN, Inches(1.3)).text_frame
        tb.word_wrap = True
        _text(tb, title, 40, True, DARK)
        info = s.shapes.add_textbox(MARGIN, Inches(4.3), W - 2 * MARGIN, Inches(1.8)).text_frame
        info.word_wrap = True
        for i, line in enumerate(lines):
            _text(info, line, 16, False, MUTED, first=(i == 0))
        _box(s, MARGIN, Inches(6.55), Inches(1.4), Pt(3), GREEN)
        foot = s.shapes.add_textbox(MARGIN, Inches(6.7), W - 2 * MARGIN, Inches(0.4)).text_frame
        _text(foot, "Allura Enterprise  ·  Confidential, for internal use", 11, False, MUTED)
        return s

    def section_slide(self, title, caption=None):
        """A content slide: title and caption at the top, logo top right, footer; returns (slide, top of the content)."""
        self.count += 1
        s = self.prs.slides.add_slide(self.blank)
        _box(s, 0, 0, Inches(0.14), H, GREEN)
        tb = s.shapes.add_textbox(MARGIN, Inches(0.4), Inches(10), Inches(0.7)).text_frame
        tb.word_wrap = True
        _text(tb, title, 28, True, DARK)
        if caption:
            cap = s.shapes.add_textbox(MARGIN, Inches(1.05), Inches(10.5), Inches(0.45)).text_frame
            cap.word_wrap = True
            _text(cap, caption, 13, False, MUTED)
        if os.path.isfile(LOGO):
            s.shapes.add_picture(LOGO, W - MARGIN - Inches(1.7), Inches(0.42), height=Inches(0.55))
        _box(s, MARGIN, H - Inches(0.55), W - 2 * MARGIN, Pt(1), LINE)
        foot = s.shapes.add_textbox(MARGIN, H - Inches(0.5), W - 2 * MARGIN, Inches(0.35)).text_frame
        _text(foot, "Allura Enterprise  ·  Inquiry & Operations Report", 10, False, MUTED)
        num = s.shapes.add_textbox(W - MARGIN - Inches(1), H - Inches(0.5), Inches(1), Inches(0.35)).text_frame
        _text(num, str(self.count + 1), 10, False, MUTED, PP_ALIGN.RIGHT)
        return s, Inches(1.65)

    # ------------------------------------------------------------------ content
    def add_figures(self, slide, top, figures):
        """figures: [(label, value, note)]; tiles in rows of three."""
        cols = 3 if len(figures) > 4 else max(1, len(figures))
        gap = Inches(0.3)
        tile_w = int((W - 2 * MARGIN - gap * (cols - 1)) / cols)
        tile_h = Inches(2.05) if len(figures) > cols else Inches(2.6)
        for i, (label, value, note) in enumerate(figures):
            x = MARGIN + (tile_w + gap) * (i % cols)
            y = top + (tile_h + gap) * (i // cols)
            tile = _box(slide, x, y, tile_w, tile_h, LIGHT, None, MSO_SHAPE.ROUNDED_RECTANGLE)
            tile.adjustments[0] = 0.08
            tf = tile.text_frame
            tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
            tf.margin_left = tf.margin_right = Inches(0.3)
            _text(tf, label.upper(), 12, True, MUTED, PP_ALIGN.LEFT)
            _text(tf, value, 36, True, DARK, PP_ALIGN.LEFT, first=False)
            if note:
                _text(tf, note, 12, False, INK, PP_ALIGN.LEFT, first=False)

    def add_bullets(self, slide, top, items):
        tf = slide.shapes.add_textbox(MARGIN, top, W - 2 * MARGIN, H - top - Inches(0.8)).text_frame
        tf.word_wrap = True
        for i, item in enumerate(items):
            p = _text(tf, "•  " + item, 18, False, INK, first=(i == 0))
            p.space_after = Pt(12)

    def _chart_frame(self, slide, top, kind, data, legend):
        gf = slide.shapes.add_chart(kind, MARGIN, top, W - 2 * MARGIN, H - top - Inches(0.75), data)
        chart = gf.chart
        _style_chart(chart, legend)
        return chart

    def add_line_chart(self, slide, top, categories, series):
        """series: [(name, values, '#hex', dashed)]"""
        data = CategoryChartData()
        data.categories = categories
        for name, values, _c, _d in series:
            data.add_series(name, values)
        chart = self._chart_frame(slide, top, XL_CHART_TYPE.LINE, data, len(series) > 1)
        for plot_series, (_n, _v, colour, dashed) in zip(chart.plots[0].series, series):
            plot_series.format.line.color.rgb = _rgb(colour)
            plot_series.format.line.width = Pt(2.75)
            plot_series.smooth = False
            if dashed:
                from pptx.enum.dml import MSO_LINE_DASH_STYLE
                plot_series.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        chart.value_axis.has_major_gridlines = True
        chart.value_axis.major_gridlines.format.line.color.rgb = LINE
        chart.value_axis.format.line.fill.background()
        chart.category_axis.format.line.color.rgb = LINE
        chart.category_axis.tick_labels.font.size = Pt(11)
        return chart

    def add_doughnut(self, slide, top, labels, values, colours):
        data = CategoryChartData()
        data.categories = labels
        data.add_series("Inquiries", values)
        chart = self._chart_frame(slide, top, XL_CHART_TYPE.DOUGHNUT, data, True)
        chart.legend.position = XL_LEGEND_POSITION.RIGHT
        plot = chart.plots[0]
        plot.has_data_labels = True
        plot.data_labels.font.size, plot.data_labels.font.bold = Pt(14), True
        plot.data_labels.font.color.rgb = WHITE
        plot.data_labels.show_value, plot.data_labels.show_category_name = True, False
        for point, colour in zip(plot.series[0].points, colours):
            point.format.fill.solid()
            point.format.fill.fore_color.rgb = _rgb(colour)
        return chart

    def add_bar(self, slide, top, labels, values, name="Inquiries", colours=None):
        """Horizontal bars, first label at the top; colours: one '#hex' per bar (default Allura Green)."""
        data = CategoryChartData()
        data.categories = list(reversed(labels))
        data.add_series(name, list(reversed(values)))
        chart = self._chart_frame(slide, top, XL_CHART_TYPE.BAR_CLUSTERED, data, False)
        plot = chart.plots[0]
        plot.gap_width = 60
        plot.has_data_labels = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        plot.data_labels.font.size = Pt(12)
        plot.series[0].format.fill.solid()
        plot.series[0].format.fill.fore_color.rgb = GREEN
        if colours:
            for point, colour in zip(plot.series[0].points, reversed(colours)):
                point.format.fill.solid()
                point.format.fill.fore_color.rgb = _rgb(colour)
        chart.value_axis.has_major_gridlines = True
        chart.value_axis.major_gridlines.format.line.color.rgb = LINE
        top_value = max([v for v in values if v is not None] + [1])
        step = max(1, -(-top_value // 5))                   # about five gridlines, whole numbers
        chart.value_axis.maximum_scale, chart.value_axis.minimum_scale = step * (-(-top_value // step) + 1), 0
        chart.value_axis.major_unit = step
        chart.category_axis.tick_labels.font.size = Pt(12)
        return chart

    def add_table(self, slide, top, headers, rows, widths=None, max_rows=12):
        rows = rows[:max_rows] or [["No data"] + [""] * (len(headers) - 1)]
        total_w = W - 2 * MARGIN
        row_h = Inches(0.42)
        shape = slide.shapes.add_table(len(rows) + 1, len(headers), MARGIN, top, total_w, row_h * (len(rows) + 1))
        table = shape.table
        widths = widths or [1] * len(headers)
        for i, w in enumerate(widths):
            table.columns[i].width = Emu(int(total_w * w / sum(widths)))
        for r, cells in enumerate([headers] + rows):
            for c, value in enumerate(cells):
                cell = table.cell(r, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = LIGHT if r == 0 else (WHITE if r % 2 else RGBColor(0xFB, 0xFC, 0xF9))
                cell.margin_left = cell.margin_right = Inches(0.12)
                tf = cell.text_frame
                tf.clear()
                _text(tf, value, 13 if r else 12, r == 0, DARK if r == 0 else INK,
                      PP_ALIGN.RIGHT if c > 0 and r > 0 and str(value).replace('%', '').replace('.', '').isdigit() else None)
        return table

    def add_summary(self, slide, top, figures, points):
        """Closing slide: headline numbers stacked on the left, the main points on the right."""
        left_w = Inches(3.6)
        row_h = Inches(1.15)
        for i, (label, value) in enumerate(figures):
            y = top + (row_h + Inches(0.12)) * i
            tile = _box(slide, MARGIN, y, left_w, row_h, LIGHT, None, MSO_SHAPE.ROUNDED_RECTANGLE)
            tile.adjustments[0] = 0.1
            tf = tile.text_frame
            tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
            tf.margin_left = Inches(0.25)
            _text(tf, label.upper(), 11, True, MUTED, PP_ALIGN.LEFT)
            _text(tf, value, 26, True, DARK, PP_ALIGN.LEFT, first=False)
        x = MARGIN + left_w + Inches(0.5)
        head = slide.shapes.add_textbox(x, top, W - x - MARGIN, Inches(0.5)).text_frame
        _text(head, "In short", 18, True, DARK)
        tf = slide.shapes.add_textbox(x, top + Inches(0.6), W - x - MARGIN, H - top - Inches(1.4)).text_frame
        tf.word_wrap = True
        for i, item in enumerate(points or ["No inquiries in this period."]):
            p = _text(tf, "•  " + item, 16, False, INK, first=(i == 0))
            p.space_after = Pt(12)

    def add_note(self, slide, top, text):
        tf = slide.shapes.add_textbox(MARGIN, top, W - 2 * MARGIN, Inches(0.6)).text_frame
        tf.word_wrap = True
        _text(tf, text, 16, False, MUTED)

    def to_bytes(self):
        out = io.BytesIO()
        self.prs.save(out)
        return out.getvalue()
