/*
 * Guide editor (Admin › Guides › Edit, Dec 8 item 09 and feedback; pages/admin/guides.py).
 *
 * Normal mode: #gd-visual is a word-processor area. Staff type straight into the formatted guide and use the
 * labelled buttons (.gd-cmd[data-cmd]): heading, sub-heading, normal text, bold, italic, lists, link, table,
 * add / remove table row, undo and redo. What the area holds is copied (as HTML) into the "gd-html" store a moment
 * after each change; on Save the server turns it into the stored Markdown (utils/guide_html.py).
 * Advanced mode ("Edit as plain text"): the #gd-body text box with Markdown codes and the .gd-tool[data-md] buttons.
 * window.gdInsert(item) adds an uploaded picture where the cursor was, in whichever mode is showing.
 *
 * The same editor serves Admin › News (A3, Dec 16): there the ids start with "nw-" instead of "gd-" (#nw-visual,
 * "nw-html", #nw-unsaved, #nw-tip). P() picks whichever editor is on the page; the buttons (.gd-cmd) are shared.
 */
(function () {
    var saveTimer = null, lastRange = null;

    function P() { return document.getElementById('nw-visual') ? 'nw' : 'gd'; }
    function byId(name) { return document.getElementById(P() + '-' + name); }
    function visual() { return byId('visual'); }
    function box() { return byId('body'); }
    function isVisualMode() { var v = visual(); return v && v.offsetParent !== null; }

    // ------------------------------------------------------------------ visual mode
    function pushHtml() {
        var v = visual();
        if (!v || !window.dash_clientside || !window.dash_clientside.set_props) { return; }
        window.dash_clientside.set_props(P() + '-html', { data: v.innerHTML });
    }
    function changed() {
        clearTimeout(saveTimer);
        saveTimer = setTimeout(function () { pushHtml(); snapshot(); }, 350);
        markUnsaved(true);
    }
    function markUnsaved(on) {
        var flag = byId('unsaved');
        if (flag) { flag.classList.toggle('show', on); }
    }
    window.gdMarkSaved = function () { markUnsaved(false); };
    function keepRange() {
        var v = visual(), sel = window.getSelection();
        if (v && sel && sel.rangeCount && v.contains(sel.getRangeAt(0).commonAncestorContainer)) {
            lastRange = sel.getRangeAt(0).cloneRange();
        }
    }
    function restoreRange() {
        // Only needed after the link prompt or the picture window took the focus away; when the cursor is still in
        // the guide (the buttons don't take the focus), it stays exactly where it is.
        var v = visual(), cur = window.getSelection();
        if (!v) { return; }
        if (cur && cur.rangeCount && v.contains(cur.getRangeAt(0).commonAncestorContainer)) { return; }
        v.focus();
        if (lastRange) {
            var sel = window.getSelection();
            sel.removeAllRanges();
            sel.addRange(lastRange);
        }
    }
    function cellOfSelection() {
        var sel = window.getSelection();
        var n = sel && sel.rangeCount ? sel.getRangeAt(0).startContainer : null;
        while (n && n !== visual()) {
            if (n.nodeName === 'TD' || n.nodeName === 'TH') { return n; }
            n = n.parentNode;
        }
        return null;
    }
    function note(text) {
        var el = byId('tip');
        if (!el) { return; }
        el.textContent = text;
        el.classList.add('show');
        clearTimeout(el._t);
        el._t = setTimeout(function () { el.classList.remove('show'); }, 4000);
    }

    // ---- Undo / Redo: snapshots of the whole guide, taken before each button and a moment after typing stops
    var undoStack = [], redoStack = [], lastSnap = null;
    function snapshot() {
        var v = visual();
        if (!v) { return; }
        var h = v.innerHTML;
        if (h === lastSnap) { return; }
        if (lastSnap !== null) { undoStack.push(lastSnap); if (undoStack.length > 100) { undoStack.shift(); } }
        lastSnap = h;
        redoStack = [];
    }
    window.gdResetHistory = function () { var v = visual(); undoStack = []; redoStack = []; lastSnap = v ? v.innerHTML : null; };
    function undoRedo(fromStack, toStack) {
        var v = visual();
        snapshot();
        if (!fromStack.length) { return; }
        toStack.push(v.innerHTML);
        v.innerHTML = fromStack.pop();
        lastSnap = v.innerHTML;
        caretAtEnd(v.lastElementChild || v);
        clearTimeout(saveTimer);
        saveTimer = setTimeout(pushHtml, 50);
        markUnsaved(true);
    }

    // ---- Blocks (headings, normal text, lists), done directly on the page so the result is always clean
    var BLOCKS = 'P,H1,H2,H3,H4,H5,H6,LI,DIV,BLOCKQUOTE,PRE';
    function caretAtEnd(el) {
        var r = document.createRange();
        r.selectNodeContents(el);
        r.collapse(false);
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(r);
    }
    function blockOf(node) {
        var v = visual();
        while (node && node !== v) {
            if (node.nodeType === 1 && BLOCKS.indexOf(node.nodeName) >= 0 &&
                !node.querySelector('p,h1,h2,h3,h4,li,div,blockquote,pre,table')) { return node; }
            node = node.parentNode;
        }
        return null;
    }
    function selectedBlocks() {
        var v = visual(), sel = window.getSelection();
        if (!sel || !sel.rangeCount) { return []; }
        var r = sel.getRangeAt(0);
        var first = blockOf(r.startContainer), last = blockOf(r.endContainer);
        if (!first) {                                  // loose text straight in the editor: wrap it in a paragraph
            var n = r.startContainer;
            while (n && n.parentNode !== v) { n = n.parentNode; }
            if (!n || n === v) { return []; }
            var p = document.createElement('p');
            v.insertBefore(p, n);
            p.appendChild(n);
            return [p];
        }
        if (!last || first === last) { return [first]; }
        var all = Array.prototype.filter.call(v.querySelectorAll('p,h1,h2,h3,h4,h5,h6,li,div,blockquote,pre'),
            function (el) { return el === blockOf(el.firstChild || el) || !el.querySelector('p,h1,h2,h3,h4,li,div'); });
        var out = [], on = false;
        all.forEach(function (el) {
            if (el === first) { on = true; }
            if (on && out.indexOf(el) < 0) { out.push(el); }
            if (el === last) { on = false; }
        });
        return out.length ? out : [first];
    }
    function retag(el, tag) {
        var n = document.createElement(tag);
        while (el.firstChild) { n.appendChild(el.firstChild); }
        if (!n.textContent.trim() && !n.querySelector('img')) { n.innerHTML = '<br>'; }
        el.parentNode.replaceChild(n, el);
        return n;
    }
    function unwrapItem(li) {
        // An item leaves its list as a paragraph, splitting the list around it
        var list = li.parentNode, after = document.createElement(list.nodeName);
        while (li.nextSibling) { after.appendChild(li.nextSibling); }
        var p = retag(li, 'p');
        list.parentNode.insertBefore(p, list.nextSibling);
        if (after.children.length) { list.parentNode.insertBefore(after, p.nextSibling); }
        if (!list.children.length) { list.parentNode.removeChild(list); }
        return p;
    }
    function setBlock(tag) {
        var made = selectedBlocks().map(function (b) {
            if (b.nodeName === 'LI') { b = unwrapItem(b); }
            return b.nodeName === tag.toUpperCase() ? b : retag(b, tag);
        });
        if (made.length) { caretAtEnd(made[made.length - 1]); }
    }
    function toggleList(type) {
        var blocks = selectedBlocks();
        if (!blocks.length) { return; }
        var TYPE = type.toUpperCase();
        var allItems = blocks.every(function (b) { return b.nodeName === 'LI' && b.parentNode.nodeName === TYPE; });
        if (allItems) {                                  // pressing it again turns the items back into paragraphs
            var ps = blocks.slice().reverse().map(unwrapItem).reverse();
            caretAtEnd(ps[ps.length - 1]);
            return;
        }
        if (blocks.every(function (b) { return b.nodeName === 'LI'; })) {    // bullets <-> numbering
            var lists = [];
            blocks.forEach(function (b) { if (lists.indexOf(b.parentNode) < 0) { lists.push(b.parentNode); } });
            lists.forEach(function (l) { retag(l, type); });
            caretAtEnd(blocks[blocks.length - 1]);
            return;
        }
        var list = document.createElement(type), lastLi = null;
        blocks[0].parentNode.insertBefore(list, blocks[0]);
        blocks.forEach(function (b) {
            if (b.nodeName === 'LI') { b = unwrapItem(b); }
            var li = document.createElement('li');
            while (b.firstChild) { li.appendChild(b.firstChild); }
            if (!li.textContent.trim() && !li.querySelector('img')) { li.innerHTML = '<br>'; }
            list.appendChild(li);
            if (b.parentNode) { b.parentNode.removeChild(b); }
            lastLi = li;
        });
        // A list the browser put inside a paragraph is moved out of it
        if (list.parentNode && list.parentNode.nodeName === 'P') {
            var host = list.parentNode;
            host.parentNode.insertBefore(list, host.nextSibling);
            if (!host.textContent.trim()) { host.parentNode.removeChild(host); }
        }
        caretAtEnd(lastLi);
    }

    function command(cmd) {
        restoreRange();
        document.execCommand('defaultParagraphSeparator', false, 'p');
        if (cmd === 'undo') { return undoRedo(undoStack, redoStack); }
        if (cmd === 'redo') { return undoRedo(redoStack, undoStack); }
        snapshot();
        if (cmd === 'h2' || cmd === 'h3' || cmd === 'p') {
            setBlock(cmd);
        } else if (cmd === 'bold' || cmd === 'italic') {
            document.execCommand(cmd, false, null);
        } else if (cmd === 'ul' || cmd === 'ol') {
            toggleList(cmd);
        } else if (cmd === 'link') {
            var url = window.prompt(P() === 'nw' ? 'Link to (a web address, or a page such as /products):' : 'Link to (a web address, or a guide such as /admin/guides/sop-03):', 'https://');
            if (!url || url === 'https://') { return; }
            restoreRange();
            var sel = window.getSelection();
            if (sel && sel.isCollapsed) {
                document.execCommand('insertHTML', false, '<a href="' + url.replace(/"/g, '&quot;') + '">' +
                                     url.replace(/</g, '&lt;') + '</a>');
            } else {
                document.execCommand('createLink', false, url);
            }
        } else if (cmd === 'unlink') {
            document.execCommand('unlink', false, null);
        } else if (cmd === 'table') {
            document.execCommand('insertHTML', false,
                '<table><thead><tr><th>Heading 1</th><th>Heading 2</th></tr></thead>' +
                '<tbody><tr><td>Text</td><td>Text</td></tr><tr><td>Text</td><td>Text</td></tr></tbody></table><p><br></p>');
        } else if (cmd === 'row-add' || cmd === 'row-del') {
            var cell = cellOfSelection();
            if (!cell) { note('Click inside a table first, then choose this again.'); return; }
            var row = cell.parentNode;
            if (cmd === 'row-add') {
                var copy = document.createElement('tr');
                for (var i = 0; i < row.children.length; i++) {
                    var td = document.createElement('td');
                    td.innerHTML = '<br>';
                    copy.appendChild(td);
                }
                var body = row.parentNode.nodeName === 'THEAD' ? row.parentNode.parentNode.querySelector('tbody') : null;
                if (body) { body.insertBefore(copy, body.firstChild); } else { row.parentNode.insertBefore(copy, row.nextSibling); }
            } else {
                var table = row.closest('table');
                if (table.querySelectorAll('tr').length <= 1) { table.parentNode.removeChild(table); }
                else { row.parentNode.removeChild(row); }
            }
        }
        changed();
        refreshStates();
    }

    function refreshStates() {
        ['bold', 'italic'].forEach(function (c) {
            var b = document.querySelector('.gd-cmd[data-cmd="' + c + '"]');
            if (b) {
                var on = false;
                try { on = document.queryCommandState(c); } catch (e) { on = false; }
                b.classList.toggle('is-on', on && isVisualMode());
            }
        });
    }

    // ------------------------------------------------------------------ advanced (plain text) mode
    function setValue(el, value, selStart, selEnd) {
        var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
        setter.call(el, value);
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.focus();
        el.setSelectionRange(selStart, selEnd);
    }
    function lineBounds(v, s, e) {
        var a = v.lastIndexOf('\n', s - 1) + 1, b = v.indexOf('\n', e);
        return [a, b === -1 ? v.length : b];
    }
    function applyMd(kind) {
        var el = box();
        if (!el) { return; }
        var v = el.value, s = el.selectionStart, e = el.selectionEnd, sel = v.slice(s, e);
        var before = v.slice(0, s), after = v.slice(e), out;
        if (kind === 'bold' || kind === 'italic') {
            var mark = kind === 'bold' ? '**' : '*', text = sel || (kind === 'bold' ? 'bold text' : 'italic text');
            return setValue(el, before + mark + text + mark + after, s + mark.length, s + mark.length + text.length);
        }
        if (kind === 'link') {
            var label = sel || 'link text';
            out = before + '[' + label + '](https://)' + after;
            return setValue(el, out, s + label.length + 3, s + label.length + 11);
        }
        if (kind === 'h2' || kind === 'h3' || kind === 'ul' || kind === 'ol') {
            var lb = lineBounds(v, s, e), a = lb[0], b = lb[1], n = 0;
            var lines = v.slice(a, b).split('\n').map(function (ln) {
                var bare = ln.replace(/^(#{1,6}\s+|\s*[-*]\s+|\s*\d+\.\s+)/, '');
                if (kind === 'h2') { return '## ' + (bare || 'Section heading'); }
                if (kind === 'h3') { return '### ' + (bare || 'Sub-heading'); }
                n += 1;
                return (kind === 'ul' ? '- ' : n + '. ') + (bare || 'List item');
            });
            var block = lines.join('\n');
            return setValue(el, v.slice(0, a) + block + v.slice(b), a, a + block.length);
        }
        if (kind === 'table') {
            var t = '\n\n| Heading 1 | Heading 2 |\n|---|---|\n| Text | Text |\n';
            return setValue(el, before + t + after, s + 4, s + 13);
        }
    }

    // ------------------------------------------------------------------ pictures (either mode)
    window.gdInsert = function (item) {
        if (isVisualMode()) {
            restoreRange();
            document.execCommand('insertHTML', false, item.html);
            changed();
            return;
        }
        var el = box();
        if (!el) { return; }
        var v = el.value, s = el.selectionStart != null ? el.selectionStart : v.length;
        var out = v.slice(0, s) + item.md + v.slice(el.selectionEnd != null ? el.selectionEnd : s);
        setValue(el, out, s + item.md.length, s + item.md.length);
    };

    // ------------------------------------------------------------------ events
    document.addEventListener('input', function (ev) {
        if (ev.target && ev.target.id === P() + '-visual') { changed(); }
        if (ev.target && ev.target.id === P() + '-body') { markUnsaved(true); }
    });
    document.addEventListener('selectionchange', function () { keepRange(); refreshStates(); });
    document.addEventListener('mousedown', function (ev) {       // keep the text selected when a button is pressed
        if (ev.target.closest && ev.target.closest('.gd-cmd, .gd-tool')) { ev.preventDefault(); }
    });
    document.addEventListener('click', function (ev) {
        var b = ev.target.closest && ev.target.closest('.gd-cmd[data-cmd]');
        if (b) { ev.preventDefault(); command(b.getAttribute('data-cmd')); return; }
        var t = ev.target.closest && ev.target.closest('.gd-tool[data-md]');
        if (t) { ev.preventDefault(); applyMd(t.getAttribute('data-md')); }
    });
    // Pasted pictures can't be stored from the clipboard: point to the Picture button instead
    document.addEventListener('paste', function (ev) {
        if (!ev.target.closest || !ev.target.closest('#gd-visual, #nw-visual')) { return; }
        var items = (ev.clipboardData && ev.clipboardData.items) || [];
        for (var i = 0; i < items.length; i++) {
            if (items[i].kind === 'file') {
                ev.preventDefault();
                note('To add a picture, use the “Picture” button.');
                return;
            }
        }
        setTimeout(changed, 50);
    });
    document.addEventListener('keydown', function (ev) {
        if ((ev.ctrlKey || ev.metaKey) && ev.target && ev.target.id === P() + '-visual') {
            var key = ev.key.toLowerCase();
            if (key === 'z' || key === 'y') {
                ev.preventDefault();
                if (key === 'y' || ev.shiftKey) { undoRedo(redoStack, undoStack); } else { undoRedo(undoStack, redoStack); }
                return;
            }
        }
        if ((ev.ctrlKey || ev.metaKey) && ev.target && ev.target.id === P() + '-body') {
            var k = ev.key.toLowerCase();
            if (k === 'b' || k === 'i') { ev.preventDefault(); applyMd(k === 'b' ? 'bold' : 'italic'); }
        }
    });
    // Leaving with unsaved changes asks first
    window.addEventListener('beforeunload', function (ev) {
        var flag = byId('unsaved');
        if (flag && flag.classList.contains('show')) { ev.preventDefault(); ev.returnValue = ''; }
    });
})();
