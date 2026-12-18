"""D18-04 check: every count in the Inquiries sidebar equals the length of the list that folder opens.

Run it against the LOCAL TEST COPY only (it reads, never writes):

    TEST_DB=allura_test python tests/test_inquiry_counts.py        # or: TEST_DB=allura_test pytest tests/

It refuses to run when DATABASE_URL is set, so it can never touch the live database.
For every account, it compares count_inquiry_folders() with len(search_inquiries()) for every sidebar folder,
with no filters and with each filter the Inquiries page offers (search, channel, priority, assignee, period).
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)

if os.environ.get('DATABASE_URL'):
    sys.exit("DATABASE_URL is set: this test only runs against a local test copy (set TEST_DB instead).")

import database.dbconnect as dbc  # noqa: E402

_orig = dbc._connect_kwargs


def _test_copy():
    k = _orig()
    k['database'] = os.environ.get('TEST_DB', 'allura_test')
    return k


dbc._connect_kwargs = _test_copy

from database import db_handler as D  # noqa: E402

FOLDERS = (['inbox', 'unread', 'starred', 'mine', 'archived'] + list(D.INQUIRY_STATUSES)
           + ['source:' + s for s in D.INQUIRY_SOURCES] + ['label:' + lb for lb in D.INQUIRY_LABELS])
FILTERS = [
    {},
    {'period': 'today'}, {'period': '7d'}, {'period': '30d'}, {'period': 'year'},
    {'priority': 'High'}, {'priority': 'Normal'},
    {'assignee': 'unassigned'},
    {'source': 'Contact Us'}, {'source': 'Phone'},
    {'search': 'test'}, {'search': 'ALR'},
]


def mismatches():
    bad, checked = [], 0
    accounts = D.get_all_accounts() or []
    for me in [a['id'] for a in accounts] + [None]:
        for f in FILTERS:
            counts = D.count_inquiry_folders(FOLDERS, me_id=me, **f)
            for folder in FOLDERS:
                n_list = len(D.search_inquiries(folder, me_id=me, limit=100000, **f))
                checked += 1
                if counts.get(folder) != n_list:
                    bad.append((me, f, folder, counts.get(folder), n_list))
        # also filter by each assignee, as the "Assigned to" filter does
        for a in accounts:
            counts = D.count_inquiry_folders(FOLDERS, me_id=me, assignee=str(a['id']))
            for folder in FOLDERS:
                n_list = len(D.search_inquiries(folder, me_id=me, assignee=str(a['id']), limit=100000))
                checked += 1
                if counts.get(folder) != n_list:
                    bad.append((me, {'assignee': a['id']}, folder, counts.get(folder), n_list))
    return bad, checked


def test_sidebar_counts_match_lists():
    bad, checked = mismatches()
    assert checked and not bad, bad[:10]


if __name__ == '__main__':
    bad, checked = mismatches()
    print(f"{checked} folder/filter/account combinations checked; {len(bad)} mismatches")
    for row in bad[:20]:
        print("  account %s, filters %s, folder %s: count %s, list %s" % row)
    sys.exit(1 if bad or not checked else 0)
