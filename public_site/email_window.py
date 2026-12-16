"""
"Sending email…" and result windows (D15-02, Dec 16), the same for every place the website sends an email:
inquiry replies, account invites, password resets by an administrator and "Forgot password".

    sending_window(prefix)        a window with a spinner, open while the email is being sent. It can't be
                                  closed, and the Send button is disabled meanwhile, so the same email can't go
                                  out twice.
    sending_state(prefix, *ids)   the `running=` list for the callback: opens that window and disables the buttons
    result_window(prefix)         the result: a green tick ("Email sent") or a "!" with what went wrong, plus
                                  Try again (id <prefix>-mail-retry) and Close
    result(ok, ...)               the contents for the result window, and whether Try again shows

Every send is also recorded in the email_log table (utils/mailer.py) and listed in the inquiry's or the
account's history. Website email is OFF on the current hosting plan (see CLAUDE.md), so for now the result says
"NOT emailed"; nothing here works around that.
"""
import dash_bootstrap_components as dbc
from dash import Input, Output, clientside_callback, html

from site_ui import ic as _ic
from utils.mailer import NOT_SET_UP


def sending_window(prefix, what="email"):
    return dbc.Modal(dbc.ModalBody(html.Div([
        html.Div(className="spinner-border mail-spinner", role="status"),
        html.H4(f"Sending {what}…", className="fw-bold mb-2"),
        html.P("Please wait and keep this page open. This can take up to 20 seconds.", className="mb-0 text-muted"),
    ], className="inquiry-done text-center", **{'aria-live': 'polite'})),
        id=f'{prefix}-sending', is_open=False, centered=True, backdrop='static', keyboard=False,
        className="a-modal inquiry-done-modal mail-sending-modal")


def sending_state(prefix, *button_ids):
    return ([(Output(f'{prefix}-sending', 'is_open'), True, False)]
            + [(Output(b, 'disabled'), True, False) for b in button_ids]
            + [(Output(f'{prefix}-mail-retry', 'disabled'), True, False)])


def result_window(prefix):
    return dbc.Modal(dbc.ModalBody([
        html.Div(id=f'{prefix}-mail-body'),
        html.Div([
            html.Button(_ic("Try again", "redo"), id=f'{prefix}-mail-retry', n_clicks=0,
                        className="a-btn a-btn-primary a-btn-lg", style={'display': 'none'}),
            html.Button(_ic("Close", "close"), id=f'{prefix}-mail-close', n_clicks=0,
                        className="a-btn a-btn-outline a-btn-lg"),
        ], className="modal-actions justify-content-center"),
    ]), id=f'{prefix}-mail-modal', is_open=False, centered=True, className="a-modal inquiry-done-modal")


def result_outputs(prefix, duplicate=True):
    """The three outputs a send callback fills: window open, its contents, the Try again button's style."""
    kw = {'allow_duplicate': True} if duplicate else {}
    return [Output(f'{prefix}-mail-modal', 'is_open', **kw), Output(f'{prefix}-mail-body', 'children', **kw),
            Output(f'{prefix}-mail-retry', 'style', **kw)]


def result(ok, to, info=None, saved=None, extra=None, retry=True, reference=None):
    """(open, contents, retry style). saved: what was kept even though the email failed, e.g. "The reply was
    saved to the inquiry's conversation." extra: anything to show under it (e.g. a temporary password).
    reference: the inquiry's reference number, shown with the time it was sent (D16-08)."""
    if ok:
        from utils.ph_time import now_ph
        at = now_ph().strftime('%I:%M %p').lstrip('0')            # Philippine time, e.g. 3:42 PM
        body = html.Div([html.Div("✓", className="done-tick"), html.H4("Email sent", className="fw-bold mb-2"),
                         html.P(["Sent to ", html.B(to), f" at {at}."], className="mb-0"),
                         html.P(["Reference no. ", html.B(reference)], className="mb-0 mt-1") if reference else None,
                         html.Div(extra, className="mt-3") if extra else None], className="inquiry-done text-center")
        return True, body, {'display': 'none'}
    off = NOT_SET_UP in (info or '')
    reason = ("Website email is off on the current hosting plan, so nothing was emailed. Contact the person "
              "another way (phone, or your own email)." if off else (info or "The email could not be sent."))
    body = html.Div([
        html.Div("!", className="done-tick done-tick-warn"),
        html.H4("Saved, but NOT emailed" if saved else "Email not sent", className="fw-bold mb-2"),
        html.P([html.Span(saved + " ") if saved else None, reason], className="mb-2"),
        html.P(["To: ", html.B(to)] + ([" · Reference no. ", html.B(reference)] if reference else []),
               className="small text-muted mb-0") if to else None,
        html.Div(extra, className="mt-3") if extra else None,
    ], className="inquiry-done text-center")
    return True, body, ({} if retry else {'display': 'none'})


def register_close(prefix):
    clientside_callback(
        "function(n) { if (!n) { return window.dash_clientside.no_update; } return false; }",
        Output(f'{prefix}-mail-modal', 'is_open', allow_duplicate=True),
        Input(f'{prefix}-mail-close', 'n_clicks'),
        prevent_initial_call=True,
    )
