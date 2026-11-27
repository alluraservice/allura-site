"""
Social Media Files (admin sidebar › Website). UAT D-19 / D-10: social media files stay in Google Drive,
but staff open them straight from the admin site instead of finding their way through Drive.
The folder links are set in Website Content › Site settings › Google Drive links.
"""
import dash
from dash import html

import admin_ui as ui
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/admin/social-media')


def _card(title, text, url, tip=None):
    return html.Div([
        html.Div(html.H6(title), className="a-card-head"),
        html.Div([
            html.P(text, className="mb-3"),
            ui.drive_button(url),
            html.Div(tip, className="a-help mt-3") if tip else None,
        ], className="a-card-body"),
    ], className="a-card mb-3")


def layout(*args, **kwargs):
    s = site_settings()
    pages = [html.A(label, href=s[key], target='_blank', rel='noopener', className="a-btn a-btn-outline")
             for label, key in (("Facebook page ↗", 'facebook_url'), ("LinkedIn page ↗", 'linkedin_url')) if s.get(key)]
    return html.Div([
        ui.page_header("Social Media Files",
                       "Launch posts, captions and brand files stay in Google Drive. Open them from here.",
                       crumbs="Admin  /  Website  /  Social Media Files"),
        html.Div([
            _card("Social media posts and captions",
                  "The 02 Social Media folder: launch posts in each size (square 1:1 and others) and their captions.",
                  s.get('drive_social_url'),
                  tip=["To save a post to this computer: in Google Drive, right-click the file and choose ",
                       html.B("Download"), " (Drive has no “Save” option). It goes to your Downloads folder."]),
            _card("Brand Library",
                  "Logos, letterhead and templates. These are the editable master files: make a copy before you change one.",
                  s.get('drive_brand_url')),
            _card("All Allura Website Files",
                  "The main Google Drive folder, kept as the back-up of everything above.",
                  s.get('drive_files_url')),
            html.Div([
                html.Div(html.H6("Post on"), className="a-card-head"),
                html.Div(html.Div(pages, className="d-flex gap-2 flex-wrap") if pages else
                         html.Div("No social media pages are set in Website Content › Site settings.", className="text-muted"),
                         className="a-card-body"),
            ], className="a-card"),
        ], className="admin-container", style={'maxWidth': '900px'}),
    ], className="admin-shell")
