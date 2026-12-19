"""D19-10 checks for the quotation rules and the PDF (utils/quotations.py, utils/quotation_pdf.py).

Needs no database: the template is passed in and no photo is used. Made-up data only (this repository is public).

    python tests/test_quotations.py          # or: pytest tests/test_quotations.py
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)

from utils import quotations as Q  # noqa: E402

TEMPLATE = {
    'ref_label': "Quotation No.:", 'greeting': "Greetings!", 'opening': "Please refer to the quotation below.",
    'bank_name': "Sample Bank", 'account_name': "Sample Account", 'account_label': "Account No.",
    'account_number': "0000 000 000", 'closing': "Thank you.", 'contact_number': '',
    '_site': {'company_name': "Allura Enterprise", 'phone': "+63 900 000 0000", 'email': "info@example.com",
              'website': "example.com", 'head_office': "Sample Head Office", 'main_office': "Sample Main Office"},
}


def _service_doc(**extra):
    """A quotation as saved before Dec 19 (no D19-10 fields)."""
    doc = {'quotation_no': '2026-TEST', 'date': '2026-12-19',
           'recipient': {'name': 'Dr. Test Person', 'institution': 'Sample Hospital'},
           'salutation': 'Dear Dr. Person,', 'opening': "Greetings!\n\nPlease refer to the quotation below.",
           'lines': [{'kind': 'item', 'title': 'REPAIR — Sample Unit', 'qty': '1', 'unit': 'lot',
                      'price': '1,000.00', 'details': 'Scope of Work\n- Test part | 1,000.00'}],
           'vat': 'none', 'terms': {'delivery': 'Thirty days.', 'validity': 'Thirty days.'},
           'closing': 'Thank you.', 'signatories': {'prepared': {'name': 'Test Preparer', 'title': 'Sales'}}}
    doc.update(extra)
    return doc


def _pages(pdf_bytes):
    import re
    return len(re.findall(rb"/Type\s*/Page[^s]", pdf_bytes))


# ------------------------------------------------------------------ Pos. numbers with free items
def test_pos_numbers_paid_first_then_free():
    doc = {'offer': {'items': [
        {'qty': '1', 'name': 'Sample Console'},
        {'qty': '1', 'name': 'Sample Free UPS', 'free': True},          # typed in the middle
        {'qty': '2', 'name': 'Sample Probe', 'included': False},
        {'qty': '', 'name': '', 'desc': ''},                            # empty row: left out
        {'qty': '1', 'name': 'Sample Free Recorder', 'free': True},
    ]}}
    paid, free = Q.offer_items(doc)
    assert [(r['pos'], r['name']) for r in paid] == [(1, 'Sample Console'), (2, 'Sample Probe')]
    assert [(r['pos'], r['name']) for r in free] == [(3, 'Sample Free UPS'), (4, 'Sample Free Recorder')]
    assert paid[1]['included'] is False and paid[0]['included'] is True     # ticked by default
    assert paid[1]['qty_text'] == '2' and free[0]['qty_text'] == '1'


def test_no_offer_means_nothing_to_print():
    assert Q.offer_items({}) == ([], [])
    assert Q.offer_items({'offer': None}) == ([], [])


# ------------------------------------------------------------------ description rules (B3)
def test_description_rules():
    blocks = Q.parse_description("Introduction:\n\nLine one\nLine two\n\n**Bold heading:**\n- first\n- second\n\n\n")
    assert blocks == [('text', ['Introduction:']), ('gap',), ('text', ['Line one', 'Line two']), ('gap',),
                      ('text', ['**Bold heading:**']), ('bullet', 'first'), ('bullet', 'second')]


def test_description_cell_name_art_and_no_repeat():
    bold, blocks = Q.description_cell({'name': 'Sample Console',
                                       'desc': "Sample Console\nArt.Nr: TEST001\n\nA made-up console."})
    assert bold == ['Sample Console', 'Art.Nr: TEST001']
    assert blocks == [('text', ['A made-up console.'])]
    bold, blocks = Q.description_cell({'name': 'Sample Arm', 'desc': ''})
    assert bold == ['Sample Arm'] and blocks == []


def test_bold_segments():
    assert Q.segments("Balance **of 50% payable** with PDC") == [("Balance ", False), ("of 50% payable", True),
                                                                 (" with PDC", False)]
    assert Q.segments("no stars") == [("no stars", False)]


def test_bold_and_line_breaks_in_terms_pdf_markup():
    from utils.quotation_pdf import _e, _rich
    assert _rich("1-year\n**TOTAL: 3-year**") == "1-year<br/><b>TOTAL: 3-year</b>"
    plain = "Within 30 days & <PO>\nsecond line"
    assert _rich(plain) == _e(plain)               # text without stars prints exactly as before


# ------------------------------------------------------------------ terms order and labels (A4)
def test_old_quotation_keeps_old_labels_and_order():
    rows = Q.term_rows(_service_doc())
    assert rows == [("Delivery Leadtime", 'Thirty days.'), ("Validity", 'Thirty days.')]


def test_new_quotation_labels_and_order():
    doc = _service_doc(term_labels=dict(Q.TERMS),
                       term_order=['warranty', 'payment', 'validity', 'delivery', 'machine_origin'],
                       terms={'delivery': 'D', 'validity': 'V', 'warranty': 'W', 'payment': 'P',
                              'machine_origin': 'Testville', 'scope_of_work': ''})
    assert [x[0] for x in Q.term_rows(doc)] == ["Warranty", "Payment Terms", "Price Validity", "Delivery Lead Time",
                                                "Machine Origin"]


# ------------------------------------------------------------------ opening (A3), paste rows, checks
def test_default_opening():
    t = {'greeting': "Greetings!", 'opening': "Please refer to the quotation below."}
    assert Q.default_opening(t) == "Greetings!\n\nPlease refer to the quotation below."
    new = Q.default_opening(t, 'Sample Principal Co.', 'Sample Imaging System')
    assert new.endswith("On behalf of our principal, Sample Principal Co., we are pleased to submit our price offer "
                        "for the Sample Imaging System for your perusal.")
    assert Q.is_default_opening(new, t) and Q.is_default_opening(Q.default_opening(t), t)
    assert not Q.is_default_opening("Greetings!\n\nMy own words.", t)


def test_paste_rows():
    text = "Qty\tName\tArt. Nr\n1\tSample Console\tTEST001\n2\tSample Probe\tTEST002\n\nSample Printer\n"
    assert Q.paste_rows(text) == [{'qty': '1', 'name': 'Sample Console', 'art': 'TEST001'},
                                  {'qty': '2', 'name': 'Sample Probe', 'art': 'TEST002'},
                                  {'qty': '1', 'name': 'Sample Printer', 'art': ''}]


def test_check_offer():
    probs = Q.check_offer([{'key': 1, 'qty': 'abc', 'name': 'Sample'}, {'key': 2, 'qty': '1', 'name': '', 'desc': 'x'},
                           {'key': 3, 'qty': '', 'name': '', 'desc': ''}])
    assert [(p[2], p[3]) for p in probs] == [('qty', 1), ('name', 2)]


# ------------------------------------------------------------------ two or more machines (Dec 19)
def _two_machines(**extra):
    doc = _service_doc(summary_layout='price', product='', lines=[
        {'kind': 'item', 'title': 'Sample Imaging System', 'qty': '1', 'unit': 'unit', 'price': '1,000,000.00'},
        {'kind': 'bundle', 'title': 'Sample Workstation', 'qty': '1', 'unit': 'unit', 'price': ''}],
        offer={'machines': [{'name': ''}, {'name': ''}], 'items':
               [{'qty': '1', 'name': f'Sample Part A{i}', 'machine': 0} for i in range(1, 6)]
               + [{'qty': '1', 'name': 'Sample Free Cable', 'machine': 0, 'free': True}]
               + [{'qty': '1', 'name': f'Sample Part B{i}', 'machine': 1} for i in range(1, 4)]})
    doc.update(extra)
    return doc


def test_two_machines_numbering_runs_on():
    groups, free = Q.offer_groups(_two_machines())
    assert [h for h, _ in groups] == ['Sample Imaging System', 'Sample Workstation']    # named after the lines
    assert [r['pos'] for r in groups[0][1]] == [1, 2, 3, 4, 5]
    assert [r['pos'] for r in groups[1][1]] == [6, 7, 8]
    assert [(r['pos'], r['name']) for r in free] == [(9, 'Sample Free Cable')]          # free items last


def test_machine_names_and_old_docs():
    groups, _ = Q.offer_groups(_two_machines(offer={'machines': [{'name': 'Sample Main'}, {'name': 'Sample Second'}],
                                                    'items': [{'name': 'X', 'machine': 0}, {'name': 'Y', 'machine': 1}]}))
    assert [h for h, _ in groups] == ['Sample Main', 'Sample Second']
    old = _service_doc(product='Sample Imaging System', offer={'items': [{'name': 'X'}, {'name': 'Y', 'free': True}]})
    groups, free = Q.offer_groups(old)                                                  # saved before Dec 19
    assert [(h, [r['pos'] for r in g]) for h, g in groups] == [('Sample Imaging System', [1])]
    assert [r['pos'] for r in free] == [2]


def test_bundle_line_shares_the_price():
    computed, problems = Q.compute(_two_machines()['lines'])
    assert problems == []                                       # no Unit price needed on the bundled line
    assert [(c['no'], c['bundle']) for c in computed] == [(1, False), (None, True)]
    _, grand, _ = Q.totals(computed, 'none')
    assert grand == 1000000
    _, problems = Q.compute([{'kind': 'bundle', 'title': 'Sample', 'price': ''}])
    assert problems and 'item line above' in problems[0][1]


def test_two_machines_pdf_pages():
    from utils.quotation_pdf import make_pdf
    one = make_pdf(_two_machines(offer={'items': [{'name': 'X'}]}), dict(TEMPLATE))
    two = make_pdf(_two_machines(), dict(TEMPLATE))
    assert _pages(two) == _pages(one) + 2      # Overview 2 and Descriptions 2 each start a page; Free Items don't


# ------------------------------------------------------------------ the PDF
def test_old_quotation_pdf_unchanged_page_count():
    from utils.quotation_pdf import make_pdf
    old = make_pdf(_service_doc(), dict(TEMPLATE))
    with_empty_offer = make_pdf(_service_doc(offer=None, summary_layout='detailed'), dict(TEMPLATE))
    assert old[:4] == b'%PDF' and _pages(old) == _pages(with_empty_offer)


def test_equipment_pdf_has_offer_pages():
    from utils.quotation_pdf import make_pdf
    items = [{'qty': '1', 'name': f'Sample Component {i}', 'desc': f'Art.Nr: TEST{i:03d}\n\nMade-up text.'}
             for i in range(1, 23)]
    items += [{'qty': '1', 'name': 'Sample Free Item', 'free': True}]
    doc = _service_doc(summary_layout='price', vat='incl', product='Sample Imaging System',
                       term_labels=dict(Q.TERMS), offer={'items': items})
    data = make_pdf(doc, dict(TEMPLATE))
    plain = make_pdf(_service_doc(), dict(TEMPLATE))
    assert _pages(data) >= _pages(plain) + 2       # Offer Overview and Offer Descriptions start on new pages


if __name__ == '__main__':
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
            print("ok ", name)
    print(f"{n} tests passed")
