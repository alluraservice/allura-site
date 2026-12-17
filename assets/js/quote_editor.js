/* R4-13 (Dec 16 Round 4 UAT): quotation line items (Admin › Inquiries › Print / PDF › Quotation).
   Enter moves to the next box (Title → Qty → Unit → Unit price → next line). Enter in the last box of the
   last line adds a new line and puts the cursor in its Title. Shift+Enter moves back. Only the one-line boxes
   (class qli-nav) take part: More title lines and Details keep Enter for a new line, and boxes hidden on a cost
   line (Qty, Unit) are skipped (Part E, Dec 17).
   Backspace is left alone: these are ordinary text boxes, so it deletes one character (R4-14). */
(function () {
    function boxes() {
        // Dash 4 draws each box as a wrapper (class "qli") around the real <input>
        return Array.prototype.slice.call(document.querySelectorAll('#inq-pr-lines .qli-nav input'))
            .filter(function (el) { return el.offsetParent !== null; });
    }
    function focusBox(el) {
        if (!el) return;
        el.focus();
        try { el.setSelectionRange(el.value.length, el.value.length); } catch (e) { /* not a text box */ }
    }
    document.addEventListener('keydown', function (e) {
        var t = e.target;
        if (e.key !== 'Enter' || !t || t.tagName !== 'INPUT' || !t.closest || !t.closest('#inq-pr-lines .qli-nav')) return;
        e.preventDefault();
        var all = boxes();
        var i = all.indexOf(t);
        if (e.shiftKey) { focusBox(all[i - 1]); return; }
        if (i < all.length - 1) { focusBox(all[i + 1]); return; }
        // Last box of the last line: add a line, then go to its Description when it appears
        var before = all.length;
        var add = document.getElementById('inq-pr-add-row');
        if (add) add.click();
        var tries = 0;
        var timer = setInterval(function () {
            var now = boxes();
            if (now.length > before) {
                clearInterval(timer);
                focusBox(now[before]);
            } else if (++tries > 40) {
                clearInterval(timer);
            }
        }, 50);
    }, true);   // capture: the pop-up window would otherwise see the key first
})();
