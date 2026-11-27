# 11\. Technical reference

For the Technical Maintainer. Code: GitHub › alluraservice/allura-site (branch main). Hosting: Render (web service and PostgreSQL). Live database: allura\_db\_2y6q; local database: allura\_db.

## 11.1 Code structure

| Folder / file | What it holds |
| :---- | :---- |
| public\_site/index.py | Page routes and the app layout; runs the database upgrade at start-up |
| public\_site/app.py | The Dash app (gunicorn runs app:app, see Procfile) |
| public\_site/commonmodules.py | Public navbar (top green bar), Login pop-up, footer |
| public\_site/admin\_commonmodules.py | Admin menu and Logout |
| public\_site/pages/ | One file per page; pages/admin/ for the admin site, including website\_content.py (new) |
| public\_site/allubot.py | Allura Bot question tree (TREE) and logic |
| public\_site/print\_docs.py | Printed inquiry records and quotations |
| utils/site\_content.py (new) | Website Content storage, the original content (DEFAULTS), undo and restore |
| utils/mailer.py, media.py, security.py | Outgoing email; photo uploads; password rules and hashing |
| database/ | dbconnect.py (connection), db\_handler.py (queries), admin\_schema.py (tables added at start-up) |
| assets/ | css/ (00 to 09, loaded in name order), icons/, pictures/, fonts/, js/ |

## 11.2 Where website content lives now

| Content | Changed in |
| :---- | :---- |
| Phone, email, offices, maps, social links, footer text, letterhead address | Admin › Website Content › Site settings (table site\_content, key settings) |
| Home, About Us, Services text and photos | Admin › Website Content (keys home, about, services) |
| Allura Bot greeting and wording | Admin › Website Content › Allura Bot (key allubot) |
| Products | Admin › Items |
| Page layout, new sections, new Allura Bot questions, menu items | Code ([SOP-10](/admin/guides/sop-10)) |
| Original content shown when nothing was saved | utils/site\_content.py › DEFAULTS |

## 11.3 Running the site on a computer

| Step | Action |
| :---- | :---- |
| 1 | git clone https://github.com/alluraservice/allura-site.git |
| 2 | pip install \-r requirements\_v02.txt |
| 3 | Start PostgreSQL and create a database named allura\_db (settings in database/dbconnect.py). For realistic data, restore a recent backup (section 11.5). |
| 4 | cd public\_site, then python index.py. Open http://127.0.0.1:8050. |
| 5 | Without email settings, emails are saved as .eml files in outbox/ instead of being sent. |

## 11.4 Publishing and rolling back

| Step | Action |
| :---- | :---- |
| 1 | git pull, make one change, test it at computer and phone width (about 390 px in the browser's developer tools). |
| 2 | git add &lt;files&gt;, git commit \-m "clear message", git push (branch main). |
| 3 | Render deploys main automatically if Auto-Deploy is on \[To confirm\]; otherwise Manual Deploy › Deploy latest commit (Render account holder). |
| 4 | When the deploy is live, check the changed pages (hard-refresh with Ctrl+F5). |
| 5 | If it broke: git revert &lt;commit id&gt;, git push. Or redeploy the previous successful deploy in Render. |

## 11.5 Database backup and restore

| Task | Command |
| :---- | :---- |
| Back up (weekly) | pg\_dump "&lt;External Database URL&gt;" \-Fc \-f allura\_db\_YYYY-MM-DD.dump |
| Test a restore | createdb allura\_db\_restore\_test, then pg\_restore \-d allura\_db\_restore\_test allura\_db\_YYYY-MM-DD.dump |
| Restore after a database loss | Create a new Render database, pg\_restore into it, update DATABASE\_URL on the web service, redeploy |

New tables site\_content and site\_content\_history (Website Content) are included in every pg\_dump automatically. Uploaded photos are stored in the database table uploaded\_images, so they are backed up too.

## 11.6 Settings (Render environment variables)

DATABASE\_URL, SMTP\_HOST, SMTP\_PORT, SMTP\_USER, SMTP\_PASSWORD, SMTP\_FROM, SMTP\_FROM\_NAME and SITE\_URL. Never copy their values into documents, chats or the code.
