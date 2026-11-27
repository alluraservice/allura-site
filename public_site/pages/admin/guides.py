"""
Guides: SOPs & User Manual (admin sidebar › Help). UAT D-19.
For now this page explains what is coming and opens the SOPs folder in Google Drive
(link set in Website Content › Site settings › Google Drive links). The SOPs and User Manual
themselves move here as web pages, each with a Print / PDF option, once the files are supplied.
"""
import dash
from dash import html

import admin_ui as ui
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/admin/guides')


def layout(*args, **kwargs):
    s = site_settings()
    return html.Div([
        ui.page_header("Guides", "The SOPs and the User Manual for the website team.",
                       crumbs="Admin  /  Help  /  Guides"),
        html.Div([
            ui.coming_soon("The SOPs and the User Manual are moving into the admin site as easy-to-read pages, "
                           "each with a Print / PDF button (A4 or another paper size). A guide button will also "
                           "appear on the admin pages, linking to the steps for that page."),
            html.Div([
                html.Div(html.H6("Until then: open them in Google Drive"), className="a-card-head"),
                html.Div([
                    html.P("The 01 SOPs and User Manuals folder has every SOP and the User Manual.", className="mb-3"),
                    ui.drive_button(s.get('drive_sops_url')),
                ], className="a-card-body"),
            ], className="a-card"),
        ], className="admin-container", style={'maxWidth': '900px'}),
    ], className="admin-shell")
