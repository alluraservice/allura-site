"""
Reports & Analytics — an inquiry & operations report for a chosen period.

Everything in the report lives inside one `.report-sheet`. "Print report" lays that sheet out at
A4 width, scales it to fit one page, and prints ONLY the sheet (no navbar, header, filters or footer).
Use "Save as PDF" in the print dialog to get the PDF. Print logic: assets/js/admin_print.js.

Dec 8 item 10:
- "Customize report" chooses which headline figures (FIGURES) and which sections (SECTIONS) are in the report.
  The choice applies to the page, the print and the slides, and is remembered per account (accounts.report_prefs).
- "Download slides" gives a PowerPoint (.pptx) with a title slide and one slide per chosen section, with real
  PowerPoint charts in the Allura colours (utils/report_slides.py).
- To add a figure or section later (e.g. from the Reports Questionnaire): add one entry to FIGURES or SECTIONS
  with a `page` function (what the report shows) and a `slide` function (its slide). Nothing else needs changing.
"""
from datetime import datetime, timedelta

from utils.ph_time import now_ph

import dash
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from dash import Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui
from database.db_handler import (PERIOD_LABELS, get_account_by_email, get_analytics_report, get_report_prefs,
                                 set_report_prefs)

dash.register_page(__name__, path='/admin/analytics')

GREEN, GREEN_LIGHT, INK, MUTED, GRID = '#006400', '#7fb069', '#1f2e1f', '#66766a', '#edf2e6'
STATUS_COLORS = {'New': '#1d5f8f', 'Urgent': '#b42318', 'In Progress': '#c99700', 'Resolved': '#006400'}
# Charts don't read the CSS, so the brand font is named here too (loaded by assets/css/00_base.css)
FONT = dict(family="Public Sans, Arial, sans-serif", size=11, color=INK)
GRAPH_CONFIG = {'displayModeBar': False}


def _option(entry):
    """A switch in Customize report: the name, with a one-line description under it."""
    return {'label': html.Span([html.Span(entry['label'], className="opt-t"), html.Span(entry['desc'], className="opt-d")]),
            'value': entry['key']}


def layout():
    from utils.auth import current_email
    prefs = _clean_prefs(get_report_prefs(current_email()))
    customize = dbc.Collapse(html.Div([
        html.Div([
            html.Div([html.H6("Headline figures", className="mb-1"),
                      html.Div("The tiles at the top of the report.", className="a-help mb-2"),
                      dbc.Checklist(id='an-figures', value=prefs['figures'], switch=True,
                                    options=[_option(f) for f in FIGURES])],
                     className="an-custom-col"),
            html.Div([html.H6("Sections", className="mb-1"),
                      html.Div("Charts, tables and findings, in this order.", className="a-help mb-2"),
                      dbc.Checklist(id='an-sections', value=prefs['sections'], switch=True,
                                    options=[_option(x) for x in SECTIONS])],
                     className="an-custom-col"),
        ], className="an-custom-grid"),
        html.Div([
            html.Div("Your choice is used for the page, Print report and Download slides, and is remembered for "
                     "next time.", className="a-help"),
            html.Div([
                html.Button(ui.ic("Show everything", "check"), id='an-all', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
                html.Button(ui.ic("Back to the standard report", "restore"), id='an-default', n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm"),
            ], className="btns"),
        ], className="an-custom-foot"),
    ], className="a-card a-card-body mb-3 no-print an-custom"), id='an-custom', is_open=False)

    return html.Div([
        ui.page_header(
            "Reports & Analytics",
            "Inquiry demand, response performance and team workload.",
            crumbs=[ui.ADMIN_HOME, ("Reports & Analytics", None)], guide='manual-5',
            actions=[
                ui.labeled("Period", ui.select(id='an-period', value='30d', className="a-input", style={'width': '170px'},
                           options=[{'label': v, 'value': k} for k, v in PERIOD_LABELS.items()]), for_id='an-period', on_green=True),
                html.Button(ui.ic("Customize report", "settings"), id='an-custom-btn', n_clicks=0, className="a-btn a-btn-light"),
                html.Button(ui.ic("Print report", "print"), id='an-print', n_clicks=0, className="a-btn a-btn-light"),
                html.Button(ui.ic("Download slides", "download", label_id='an-slides-label'), id='an-slides', n_clicks=0,
                            className="a-btn a-btn-light", title="A PowerPoint file with one slide per section in the report"),
            ],
        ),
        html.Div([
            customize,
            html.Div("Tip: in the print dialog choose “Save as PDF” to download the one-page report.",
                     className="a-help mb-2 no-print"),
            dcc.Loading(html.Div(id='an-report'), type='dot', color='#006400'),
        ], className="admin-container"),
        html.Div(id='an-print-dummy', style={'display': 'none'}),
        dcc.Download(id='an-slides-file'),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------
def _pct(a, b):
    return f"{(a / b * 100):.0f}%" if b else "—"


def _hours(h):
    if h is None:
        return "—"
    if h < 1:
        return f"{h * 60:.0f} min"
    if h < 48:
        return f"{h:.1f} hrs"
    return f"{h / 24:.1f} days"


def _delta(cur, prev, label):
    if prev is None:
        return None
    if prev == 0:
        return html.Span(f"{'New activity' if cur else 'No change'} {label}")
    change = (cur - prev) / prev * 100
    cls = 'delta-up' if change > 0 else ('delta-down' if change < 0 else '')
    arrow = '▲' if change > 0 else ('▼' if change < 0 else '■')
    return html.Span([html.Span(f"{arrow} {abs(change):.0f}%", className=cls), f" {label}"])


def _stat(k, v, s=None, cls=''):
    return html.Div([html.Div(k, className="k"), html.Div(v, className="v"),
                     html.Div(s, className="s") if s is not None else None], className=f"stat {cls}")


def _base_layout(fig, height):
    fig.update_layout(
        height=height, margin=dict(t=8, b=28, l=36, r=10), font=FONT,
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        hoverlabel=dict(bgcolor='#ffffff', bordercolor='#e2e9d8', font=dict(family=FONT['family'], color=INK)),
        legend=dict(orientation='h', y=1.12, x=0, font=dict(size=11, color=MUTED)),
    )
    fig.update_xaxes(showgrid=False, linecolor='#d9e2cf', tickfont=dict(color=MUTED), ticks='')
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED), rangemode='tozero')
    return fig


def _graph(fig):
    # Fixed height (from the figure) + width that follows the panel: keeps charts intact on screen and in print
    return dcc.Graph(figure=fig, config=GRAPH_CONFIG, responsive=True,
                     style={'height': f"{fig.layout.height}px", 'width': '100%'})


def _buckets(start, end, granularity):
    """All bucket starts between start and end, matching Postgres date_trunc."""
    d = start.replace(hour=0, minute=0, second=0, microsecond=0)
    if granularity == 'week':
        d -= timedelta(days=d.weekday())
    elif granularity == 'month':
        d = d.replace(day=1)
    out = []
    while d <= end:
        out.append(d)
        if granularity == 'day':
            d += timedelta(days=1)
        elif granularity == 'week':
            d += timedelta(days=7)
        else:
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


# ---------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------
def _volume_chart(r):
    rows = {row['bucket'].replace(tzinfo=None): row for row in r['series']}
    start = r['start'] or (min(rows) if rows else now_ph() - timedelta(days=30))
    xs = _buckets(start, r['end'], r['granularity'])
    received = [int(rows.get(x, {}).get('received', 0)) for x in xs]
    resolved = [int(rows.get(x, {}).get('resolved', 0)) for x in xs]
    fmt = {'day': '%b %d', 'week': 'Week of %b %d', 'month': '%b %Y'}[r['granularity']]
    labels = [x.strftime(fmt) for x in xs]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=received, name='Received', mode='lines', line=dict(color=GREEN, width=2.2),
                             fill='tozeroy', fillcolor='rgba(0,100,0,.07)', customdata=labels,
                             hovertemplate='%{customdata}<br><b>%{y}</b> received<extra></extra>'))
    fig.add_trace(go.Scatter(x=xs, y=resolved, name='Since resolved', mode='lines', line=dict(color=GREEN_LIGHT, width=2, dash='dot'),
                             customdata=labels, hovertemplate='%{customdata}<br><b>%{y}</b> since resolved<extra></extra>'))
    _base_layout(fig, 230)
    fig.update_layout(hovermode='x unified')
    fig.update_yaxes(dtick=max(1, round(max(received + [1]) / 4)))
    return fig


def _status_chart(k):
    labels = ['New', 'Urgent', 'In Progress', 'Resolved']
    keys = ['new_count', 'urgent', 'in_progress', 'resolved']
    values = [int(k.get(x) or 0) for x in keys]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=.62, sort=False, direction='clockwise',
        marker=dict(colors=[STATUS_COLORS[l] for l in labels], line=dict(color='#ffffff', width=2)),
        textinfo='value', textfont=dict(color='#ffffff', size=11),
        hovertemplate='%{label}: <b>%{value}</b> (%{percent})<extra></extra>',
    ))
    total = sum(values)
    fig.add_annotation(text=f"<b style='font-size:20px'>{total}</b><br><span style='color:{MUTED}'>inquiries</span>",
                       showarrow=False, font=FONT)
    _base_layout(fig, 230)
    fig.update_layout(margin=dict(t=8, b=8, l=8, r=8), showlegend=True,
                      legend=dict(orientation='v', y=.5, x=1.02, yanchor='middle'))
    return fig


def _category_chart(cats):
    cats = list(reversed(cats[:8]))
    fig = go.Figure(go.Bar(
        x=[int(c['count']) for c in cats], y=[c['category'] for c in cats], orientation='h',
        marker=dict(color=GREEN, cornerradius=4), text=[int(c['count']) for c in cats], textposition='outside',
        textfont=dict(color=INK, size=11), cliponaxis=False,
        hovertemplate='%{y}: <b>%{x}</b> inquiries<extra></extra>',
    ))
    _base_layout(fig, max(150, 26 * len(cats) + 30))
    fig.update_layout(margin=dict(t=4, b=20, l=8, r=28), bargap=.35)
    fig.update_xaxes(showgrid=True, gridcolor=GRID, rangemode='tozero')
    fig.update_yaxes(showgrid=False, automargin=True, tickfont=dict(color=INK))
    return fig


# ---------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------
def _highlights(r):
    k, out = r['kpi'], []
    total = int(k.get('total') or 0)
    if not total:
        return [html.Li(f"No inquiries were received in this period ({r['period_label'].lower()}).")]
    line = f"{total} inquir{'y was' if total == 1 else 'ies were'} received ({r['period_label'].lower()})"
    if r['prev_total'] is not None:
        prev = r['prev_total']
        if prev:
            ch = (total - prev) / prev * 100
            line += f", {'up' if ch >= 0 else 'down'} {abs(ch):.0f}% {r['compare_label']} ({prev})"
        else:
            line += f"; there were none {r['compare_label'].replace('vs ', 'in the ')}"
    out.append(html.Li(line + "."))
    if r['categories']:
        c = r['categories'][0]
        out.append(html.Li(f"{c['category']} was the most requested category with {c['count']} inquiries ({_pct(c['count'], total)})."))
    if r['sources']:
        s = r['sources'][0]
        out.append(html.Li(f"Most inquiries came through {s['source']} ({_pct(s['count'], total)})."))
    responded = int(k.get('responded') or 0)
    if responded:
        out.append(html.Li(f"Median time to first reply was {_hours(k.get('median_response_hrs'))}; "
                           f"{responded} of {total} inquiries have been answered by email."))
    if r['open_now']:
        txt = f"{r['open_now']} inquiries are still open across all time"
        if r['oldest_open_days']:
            txt += f"; the oldest has been waiting {r['oldest_open_days']} days"
        unassigned = int(k.get('unassigned_open') or 0)
        if unassigned:
            txt += f". {unassigned} open inquiries from this period have no one assigned"
        out.append(html.Li(txt + "."))
    if r['top_clients']:
        t = r['top_clients'][0]
        if int(t['inquiry_count']) > 1:
            out.append(html.Li(f"{t['customer_name']} was the most active client with {t['inquiry_count']} inquiries."))
    return out


def _source_panel(r, total):
    rows = []
    for s in r['sources']:
        n = int(s['count'])
        rows.append(html.Tr([
            html.Td(s['source']),
            html.Td(html.Div(html.Div(style={'width': f"{(n / total * 100) if total else 0:.0f}%"}), className="bar-inline"),
                    style={'width': '45%'}),
            html.Td(n, className="num"), html.Td(_pct(n, total), className="num muted"),
        ]))
    if not rows:
        rows = [html.Tr(html.Td("No data", colSpan=4, className="muted"))]
    return html.Table([html.Thead(html.Tr([html.Th("Channel"), html.Th(""), html.Th("Count", className="num"), html.Th("Share", className="num")])),
                       html.Tbody(rows)], className="a-table")


def _clients_table(r):
    rows = [html.Tr([html.Td(c['customer_name']), html.Td(int(c['inquiry_count']), className="num"),
                     html.Td(int(c['open_count']), className="num"),
                     html.Td(ui.fmt_date(c['last_inquiry']), className="num muted nowrap")]) for c in r['top_clients']]
    if not rows:
        rows = [html.Tr(html.Td("No client activity in this period.", colSpan=4, className="muted"))]
    return html.Table([html.Thead(html.Tr([html.Th("Institution"), html.Th("Inquiries", className="num"),
                                           html.Th("Open", className="num"), html.Th("Latest", className="num")])),
                       html.Tbody(rows)], className="a-table")


def _workload_table(r):
    rows = [html.Tr([html.Td(w['name']), html.Td(int(w['assigned']), className="num"), html.Td(int(w['open']), className="num"),
                     html.Td(int(w['resolved']), className="num"), html.Td(int(w['replies']), className="num")])
            for w in r['workload']]
    if not rows:
        rows = [html.Tr(html.Td("No inquiries have been assigned in this period.", colSpan=5, className="muted"))]
    return html.Table([html.Thead(html.Tr([html.Th("Team member"), html.Th("Assigned", className="num"), html.Th("Open", className="num"),
                                           html.Th("Resolved", className="num"), html.Th("Replies", className="num")])),
                       html.Tbody(rows)], className="a-table")


# ---------------------------------------------------------------------
# What the report can contain (Dec 8 item 10). Each entry: key, label (Customize report), and
#   page(r)  -> what the report shows          slide(deck, r) -> its slide (utils/report_slides.py)
# FIGURES are the headline tiles; SECTIONS come after them, in this order.
# ---------------------------------------------------------------------
def _fig_received(r):
    total = int(r['kpi'].get('total') or 0)
    return "Inquiries received", total, _delta(total, r['prev_total'], r['compare_label']), _delta_text(total, r)


def _fig_open(r):
    note = f"Oldest waiting {r['oldest_open_days']} days" if r['oldest_open_days'] else "Nothing waiting"
    return "Open right now", r['open_now'], note, note, 'warn' if r['open_now'] else ''


def _fig_rate(r):
    k = r['kpi']
    total, resolved = int(k.get('total') or 0), int(k.get('resolved') or 0)
    return "Resolution rate", _pct(resolved, total), f"{resolved} of {total} resolved"


def _fig_reply(r):
    k = r['kpi']
    return "Median first reply", _hours(k.get('median_response_hrs')), f"{int(k.get('responded') or 0)} answered by email"


def _fig_resolve(r):
    k = r['kpi']
    return ("Avg. time to resolve", f"{k['avg_resolve_days']:.1f} days" if k.get('avg_resolve_days') else "—",
            "From received to resolved")


def _fig_unassigned(r):
    k = r['kpi']
    return ("Unassigned & open", int(k.get('unassigned_open') or 0), f"{int(k.get('high_priority') or 0)} marked high priority",
            None, 'amber' if k.get('unassigned_open') else '')


FIGURES = [
    {'key': 'received', 'label': "Inquiries received", 'value': _fig_received,
     'desc': "How many came in during the period, compared with the period before."},
    {'key': 'open', 'label': "Open right now", 'value': _fig_open,
     'desc': "Inquiries not yet resolved (all time), and how long the oldest has waited."},
    {'key': 'rate', 'label': "Resolution rate", 'value': _fig_rate,
     'desc': "The share of this period's inquiries that are resolved."},
    {'key': 'reply', 'label': "Median first reply", 'value': _fig_reply,
     'desc': "Typical time from receiving an inquiry to the first email reply."},
    {'key': 'resolve', 'label': "Avg. time to resolve", 'value': _fig_resolve,
     'desc': "Average days from received to resolved."},
    {'key': 'unassigned', 'label': "Unassigned & open", 'value': _fig_unassigned,
     'desc': "Open inquiries with no one assigned, and how many are high priority."},
]


def _figure(f, r):
    """(label, value, note for the page, note as plain text, css class) for one headline figure."""
    v = list(f['value'](r)) + [None, None]
    label, value, note, text, cls = v[0], v[1], v[2], v[3] if v[3] is not None else v[2], v[4] or ''
    return label, value, note, (text if isinstance(text, str) else ''), cls


def _delta_text(cur, r):
    prev = r['prev_total']
    if prev is None:
        return ''
    if prev == 0:
        return f"{'New activity' if cur else 'No change'} {r['compare_label']}"
    change = (cur - prev) / prev * 100
    return f"{'Up' if change > 0 else ('Down' if change < 0 else 'No change')} {abs(change):.0f}% {r['compare_label']}"


def _plain_findings(r):
    out = []
    for li in _highlights(r):
        out.append(li.children if isinstance(li.children, str) else str(li.children))
    return out


def _volume_points(r):
    rows = {row['bucket'].replace(tzinfo=None): row for row in r['series']}
    start = r['start'] or (min(rows) if rows else now_ph() - timedelta(days=30))
    xs = _buckets(start, r['end'], r['granularity'])
    fmt = {'day': '%b %d', 'week': '%b %d', 'month': '%b %Y'}[r['granularity']]
    return ([x.strftime(fmt) for x in xs], [int(rows.get(x, {}).get('received', 0)) for x in xs],
            [int(rows.get(x, {}).get('resolved', 0)) for x in xs])


def _slide_findings(deck, r):
    s, top = deck.section_slide("Key findings", f"{r['period_label']} · generated from the figures in this report")
    deck.add_bullets(s, top, _plain_findings(r))


def _slide_volume(deck, r):
    s, top = deck.section_slide("Inquiry volume", f"Received per {r['granularity']}; dashed line = how many of those are now resolved")
    labels, received, resolved = _volume_points(r)
    deck.add_line_chart(s, top, labels, [("Received", received, GREEN, False), ("Since resolved", resolved, GREEN_LIGHT, True)])


def _slide_status(deck, r):
    s, top = deck.section_slide("Status breakdown", "Inquiries received in this period, by current status")
    k = r['kpi']
    labels = ['New', 'Urgent', 'In Progress', 'Resolved']
    values = [int(k.get(x) or 0) for x in ('new_count', 'urgent', 'in_progress', 'resolved')]
    if not sum(values):
        return deck.add_note(s, top, "No inquiries in this period.")
    deck.add_bar(s, top, labels, values, colours=[STATUS_COLORS[l] for l in labels])


def _slide_categories(deck, r):
    s, top = deck.section_slide("Demand by equipment category", "Grouped from the inquiry text")
    cats = r['categories'][:8]
    if not cats:
        return deck.add_note(s, top, "No data for this period.")
    deck.add_bar(s, top, [c['category'] for c in cats], [int(c['count']) for c in cats])


def _slide_channels(deck, r):
    s, top = deck.section_slide("Inquiry channels", "Which website form the inquiry came from")
    total = int(r['kpi'].get('total') or 0)
    deck.add_table(s, top, ["Channel", "Count", "Share"],
                   [[x['source'], str(int(x['count'])), _pct(int(x['count']), total)] for x in r['sources']], [3, 1, 1])


def _slide_clients(deck, r):
    s, top = deck.section_slide("Top institutions", "Most inquiries in this period")
    deck.add_table(s, top, ["Institution", "Inquiries", "Open", "Latest"],
                   [[c['customer_name'], str(int(c['inquiry_count'])), str(int(c['open_count'])), ui.fmt_date(c['last_inquiry'])]
                    for c in r['top_clients']], [4, 1, 1, 1.5])


def _slide_workload(deck, r):
    s, top = deck.section_slide("Team workload", "Inquiries assigned in this period and email replies sent")
    deck.add_table(s, top, ["Team member", "Assigned", "Open", "Resolved", "Replies"],
                   [[w['name'], str(int(w['assigned'])), str(int(w['open'])), str(int(w['resolved'])), str(int(w['replies']))]
                    for w in r['workload']], [3, 1, 1, 1, 1])


def _panel(title, caption, body):
    return html.Div([html.H6(title), html.Div(caption, className="cap"), body], className="report-panel")


SECTIONS = [
    {'key': 'findings', 'label': "Key findings", 'wide': True, 'slide': _slide_findings,
     'desc': "A few plain sentences that sum up the figures.",
     'page': lambda r: _panel("Key findings", "Generated from the figures in this report",
                              html.Ul(_highlights(r), className="highlights"))},
    {'key': 'volume', 'label': "Inquiry volume (chart)", 'slide': _slide_volume,
     'desc': "Line chart of inquiries received over time, and how many are now resolved.",
     'page': lambda r: _panel("Inquiry volume", f"Received per {r['granularity']}; dotted line = how many of those are now resolved",
                              _graph(_volume_chart(r)))},
    {'key': 'status', 'label': "Status breakdown (chart)", 'slide': _slide_status,
     'desc': "New, Urgent, In Progress and Resolved, for this period's inquiries.",
     'page': lambda r: _panel("Status breakdown", "Inquiries received in this period, by current status",
                              _graph(_status_chart(r['kpi'])))},
    {'key': 'categories', 'label': "Demand by equipment category (chart)", 'slide': _slide_categories,
     'desc': "Which kinds of equipment people asked about most.",
     'page': lambda r: _panel("Demand by equipment category", "Grouped from the inquiry text",
                              _graph(_category_chart(r['categories'])) if r['categories']
                              else html.Div("No data", className="text-muted"))},
    {'key': 'channels', 'label': "Inquiry channels (table)", 'slide': _slide_channels,
     'desc': "Which website form each inquiry came from: product page, service page or Contact Us.",
     'page': lambda r: _panel("Inquiry channels", "Which website form the inquiry came from",
                              _source_panel(r, int(r['kpi'].get('total') or 0)))},
    {'key': 'clients', 'label': "Top institutions (table)", 'slide': _slide_clients,
     'desc': "The hospitals and clinics that sent the most inquiries.",
     'page': lambda r: _panel("Top institutions", "Most inquiries in this period", _clients_table(r))},
    {'key': 'workload', 'label': "Team workload (table)", 'slide': _slide_workload,
     'desc': "Inquiries assigned to each team member, and replies sent.",
     'page': lambda r: _panel("Team workload", "Inquiries assigned in this period and email replies sent", _workload_table(r))},
]
DEFAULT_PREFS = {'figures': [f['key'] for f in FIGURES], 'sections': [x['key'] for x in SECTIONS]}
WIDE_PAIR = ('volume', 'status')          # shown side by side with the chart wider, as in the original report


def _clean_prefs(prefs):
    """Known keys only, in the registry's order (a removed section in a saved choice is ignored)."""
    prefs = prefs if isinstance(prefs, dict) else DEFAULT_PREFS
    out = {}
    for name, reg in (('figures', FIGURES), ('sections', SECTIONS)):
        chosen = prefs.get(name)
        chosen = DEFAULT_PREFS[name] if not isinstance(chosen, list) else chosen
        out[name] = [x['key'] for x in reg if x['key'] in chosen]
    return out


# The report's figures for a period are kept for REPORT_CACHE_SECONDS (code optimization, Dec 9), so switching
# sections on and off in Customize report, printing and downloading slides don't each run all the report queries
# again. A new inquiry shows in the report within a minute.
REPORT_CACHE_SECONDS = 60
_report_cache = {}


def _report(period):
    import time
    period = period or '30d'
    hit = _report_cache.get(period)
    if hit and time.time() - hit[0] < REPORT_CACHE_SECONDS:
        return hit[1]
    r = get_analytics_report(period)
    _report_cache.clear()                     # keep only the latest period (small and never grows)
    _report_cache[period] = (time.time(), r)
    return r


@callback(
    Output('an-report', 'children'),
    Input('an-period', 'value'),
    Input('an-figures', 'value'),
    Input('an-sections', 'value'),
    State('session-admin-email', 'data'),
    State('session-admin-name', 'data'),
)
def render_report(period, figures, sections, s_email, s_name):
    r = _report(period)
    chosen = _clean_prefs({'figures': figures or [], 'sections': sections or []})
    me = get_account_by_email(s_email) if s_email else None
    prepared_by = (me or {}).get('name') or s_name or 'Allura Admin'
    if r['start']:
        span = f"{r['start']:%b %d, %Y} – {r['end']:%b %d, %Y}"
    else:
        span = f"All records up to {r['end']:%b %d, %Y}"

    figs = [_figure(f, r) for f in FIGURES if f['key'] in chosen['figures']]
    body = []
    if figs:
        body.append(html.Div([_stat(label, value, note, cls) for label, value, note, _t, cls in figs],
                             className="report-grid kpis", style={'--n': len(figs)}))
    picked = [x for x in SECTIONS if x['key'] in chosen['sections']]
    halves = []

    def flush_halves():
        while halves:
            pair = halves[:2]
            del halves[:2]
            cls = "two" if tuple(x['key'] for x in pair) == WIDE_PAIR else ("two-even" if len(pair) == 2 else "one")
            body.append(html.Div([x['page'](r) for x in pair], className=f"report-grid {cls}"))

    for x in picked:
        if x.get('wide'):
            flush_halves()
            body.append(html.Div(x['page'](r), className="report-grid"))
        else:
            halves.append(x)
    flush_halves()
    if not body:
        body = [html.Div("Nothing is selected. Choose Customize report, then switch on the figures and sections "
                         "you want.", className="a-alert a-alert-info mt-3")]

    return html.Div([
        html.Div([
            html.Div([
                html.Img(src='/assets/logos/alluralogo1.png', alt='Allura Enterprise'),
                html.Div([html.P("Inquiry & Operations Report", className="title"),
                          html.Div("Allura Enterprise  ·  Admin analytics", className="text-muted", style={'fontSize': '.8rem'})]),
            ], className="d-flex align-items-center gap-3"),
            html.Div([
                html.Div([html.B("Period: "), f"{r['period_label']} ({span})"]),
                html.Div([html.B("Generated: "), now_ph().strftime('%b %d, %Y %I:%M %p') + " (PH time)"]),
                html.Div([html.B("Prepared by: "), prepared_by]),
            ], className="meta"),
        ], className="report-head"),
        *body,
        html.Div([
            html.Span(f"Active catalog items: {r['catalog_items']}  ·  Active admin accounts: {r['active_accounts']}"),
            html.Span("Allura Enterprise  ·  Confidential, for internal use"),
        ], className="report-foot"),
    ], className="report-sheet")


# ---------- Customize report: open / close, quick choices, remembered per account
@callback(Output('an-custom', 'is_open'), Input('an-custom-btn', 'n_clicks'), State('an-custom', 'is_open'),
          prevent_initial_call=True)
def toggle_customize(n, is_open):
    return not is_open if n else no_update


@callback(
    Output('an-figures', 'value'), Output('an-sections', 'value'),
    Input('an-all', 'n_clicks'), Input('an-default', 'n_clicks'),
    prevent_initial_call=True,
)
def quick_choice(_all, _default):
    if not ctx.triggered or not ctx.triggered[0].get('value'):
        raise dash.exceptions.PreventUpdate
    return list(DEFAULT_PREFS['figures']), list(DEFAULT_PREFS['sections'])


@callback(
    Output('an-print-dummy', 'title'),
    Input('an-figures', 'value'), Input('an-sections', 'value'),
    prevent_initial_call=True,
)
def remember_choice(figures, sections):
    from utils.auth import current_email
    set_report_prefs(current_email(), _clean_prefs({'figures': figures or [], 'sections': sections or []}))
    return no_update


# ---------- Download slides (.pptx)
@callback(
    Output('an-slides-file', 'data'),
    Input('an-slides', 'n_clicks'),
    State('an-period', 'value'),
    State('an-figures', 'value'),
    State('an-sections', 'value'),
    State('session-admin-name', 'data'),
    running=[(Output('an-slides', 'disabled'), True, False),
             (Output('an-slides-label', 'children'), "Preparing slides…", "Download slides")],
    prevent_initial_call=True,
)
def download_slides(n, period, figures, sections, s_name):
    if not n:
        raise dash.exceptions.PreventUpdate
    from utils.auth import current_email
    from utils.report_slides import Deck
    r = _report(period)
    chosen = _clean_prefs({'figures': figures or [], 'sections': sections or []})
    me = get_account_by_email(current_email()) or {}
    span = (f"{r['start']:%b %d, %Y} – {r['end']:%b %d, %Y}" if r['start'] else f"All records up to {r['end']:%b %d, %Y}")
    deck = Deck()
    deck.title_slide("Inquiry & Operations Report",
                     [f"{r['period_label']}  ·  {span}",
                      f"Generated {now_ph().strftime('%b %d, %Y %I:%M %p')} (PH time)",
                      f"Prepared by {me.get('name') or s_name or 'Allura Admin'}"])
    figs = [_figure(f, r) for f in FIGURES if f['key'] in chosen['figures']]
    if figs:
        s, top = deck.section_slide("Headline figures", f"{r['period_label']} ({span})")
        deck.add_figures(s, top, [(label, str(value), text) for label, value, _n, text, _c in figs])
    for x in SECTIONS:
        if x['key'] in chosen['sections']:
            x['slide'](deck, r)
    # Last slide: a one-page summary (headline numbers and the main findings), whatever was chosen
    s, top = deck.section_slide("Summary", f"{r['period_label']} ({span})")
    deck.add_summary(s, top, [(label, str(value)) for label, value, _n, _t, _c in
                              [_figure(f, r) for f in FIGURES if f['key'] in ('received', 'open', 'rate', 'reply')]],
                     _plain_findings(r)[:4])
    stamp = now_ph().strftime('%Y-%m-%d')
    payload = dcc.send_bytes(deck.to_bytes(), f"Allura Inquiry Report {stamp} ({r['period_label']}).pptx")
    del deck                                  # the file is built once, sent, and not kept (code optimization)
    from utils.media import release_memory
    release_memory()
    return payload


# ---------------------------------------------------------------------
# Print: handled in the browser by assets/admin_print.js
# ---------------------------------------------------------------------
clientside_callback(
    """
    function(n) {
        if (n > 0 && window.alluraPrintReport) { window.alluraPrintReport(); }
        return '';
    }
    """,
    Output('an-print-dummy', 'children'),
    Input('an-print', 'n_clicks'),
    prevent_initial_call=True,
)
