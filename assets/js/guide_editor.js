/*
 * Guide editor formatting buttons (Admin › Guides › Edit, Dec 8 item 09; pages/admin/guides.py).
 * Each toolbar button has data-md="h2|h3|bold|italic|ul|ol|link|table". Clicking it wraps the selected text in
 * the guide text box (#gd-body), or inserts a short example where the cursor is, in Markdown, so staff never have
 * to type Markdown themselves. window.gdInsert(text) is also used to add an uploaded picture at the cursor.
 * The text box is a React (Dash) component, so the new value is set through the native setter and an "input"
 * event, which updates Dash (preview and Save) the same way typing does.
 */
(function () {
    function box() { return document.getElementById('gd-body'); }

    function setValue(el, value, selStart, selEnd) {
        var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
        setter.call(el, value);
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.focus();
        el.setSelectionRange(selStart, selEnd);
    }

    function lineBounds(v, s, e) {
        var a = v.lastIndexOf('\n', s - 1) + 1;
        var b = v.indexOf('\n', e);
        return [a, b === -1 ? v.length : b];
    }

    function apply(kind) {
        var el = box();
        if (!el) { return; }
        var v = el.value, s = el.selectionStart, e = el.selectionEnd, sel = v.slice(s, e);
        var before = v.slice(0, s), after = v.slice(e), out, a, b;

        if (kind === 'bold' || kind === 'italic') {
            var mark = kind === 'bold' ? '**' : '*';
            var text = sel || (kind === 'bold' ? 'bold text' : 'italic text');
            out = before + mark + text + mark + after;
            return setValue(el, out, s + mark.length, s + mark.length + text.length);
        }
        if (kind === 'link') {
            var label = sel || 'link text';
            out = before + '[' + label + '](https://)' + after;
            var urlAt = s + label.length + 3;
            return setValue(el, out, urlAt, urlAt + 8);
        }
        if (kind === 'h2' || kind === 'h3' || kind === 'ul' || kind === 'ol') {
            var lb = lineBounds(v, s, e);
            a = lb[0]; b = lb[1];
            var lines = v.slice(a, b).split('\n');
            var n = 0;
            lines = lines.map(function (ln) {
                var bare = ln.replace(/^(#{1,6}\s+|\s*[-*]\s+|\s*\d+\.\s+)/, '');
                if (kind === 'h2') { return '## ' + (bare || 'Section heading'); }
                if (kind === 'h3') { return '### ' + (bare || 'Sub-heading'); }
                if (!bare.trim() && lines.length > 1) { return ln; }
                n += 1;
                return (kind === 'ul' ? '- ' : n + '. ') + (bare || 'List item');
            });
            var block = lines.join('\n');
            out = v.slice(0, a) + block + v.slice(b);
            return setValue(el, out, a, a + block.length);
        }
        if (kind === 'table') {
            var t = '\n| Column 1 | Column 2 |\n|---|---|\n| Text | Text |\n| Text | Text |\n';
            if (before && !/\n\n$/.test(before)) { t = (/\n$/.test(before) ? '\n' : '\n\n') + t.slice(1); }
            out = before + t + after;
            return setValue(el, out, s + t.indexOf('Column 1'), s + t.indexOf('Column 1') + 8);
        }
    }

    window.gdInsert = function (text) {
        var el = box();
        if (!el) { return; }
        var v = el.value, s = el.selectionStart != null ? el.selectionStart : v.length;
        var out = v.slice(0, s) + text + v.slice(el.selectionEnd != null ? el.selectionEnd : s);
        setValue(el, out, s + text.length, s + text.length);
    };

    document.addEventListener('click', function (ev) {
        var btn = ev.target.closest && ev.target.closest('.gd-tool[data-md]');
        if (!btn) { return; }
        ev.preventDefault();
        apply(btn.getAttribute('data-md'));
    });
    // Keep the selection in the text box when a button is pressed (mousedown would otherwise move the focus)
    document.addEventListener('mousedown', function (ev) {
        if (ev.target.closest && ev.target.closest('.gd-tool[data-md]')) { ev.preventDefault(); }
    });
    // Ctrl/Cmd+B and Ctrl/Cmd+I in the text box
    document.addEventListener('keydown', function (ev) {
        if (!(ev.ctrlKey || ev.metaKey) || !ev.target || ev.target.id !== 'gd-body') { return; }
        var k = ev.key.toLowerCase();
        if (k === 'b' || k === 'i') { ev.preventDefault(); apply(k === 'b' ? 'bold' : 'italic'); }
    });
})();
