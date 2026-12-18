/* D18-02 (Dec 18): missing or invalid fields are highlighted.
   When Save, Print / PDF or another submit finds problems, the server puts a hidden marker in the problem window:
   <div class="field-marks" data-fields='[{"id": "...", "msg": "..."}]'> (admin_ui.problem_body / field_marks).
   This script then:
     1. gives each listed field a light red background and a 2px red border (class field-missing, 05_admin.css) and
        the message under it, unless the field already shows its own message (e.g. the quotation line checks);
     2. labels the window's button "OK, I'll fix it"; when the window closes, scrolls to the first highlighted field
        and puts the cursor in it;
     3. removes a field's highlight as soon as it is filled in correctly (typed in, chosen in a list).
   No callback is needed per form: any problem window that names its fields gets this behaviour. */
(function () {
    var pending = null;   // {marker, fields: [element]} until the window closes

    function control(el) {
        if (!el) return null;
        if (el.matches && el.matches('input, textarea, select, .dash-dropdown, [contenteditable="true"]')) return el;
        if (el.querySelector('input[type="radio"]')) return el;          // a group of choices: mark the whole group
        return el.querySelector('input:not([type="hidden"]), textarea, select, .dash-dropdown, [contenteditable="true"]') || el;
    }
    var msgs = new WeakMap();   // field -> its message element
    function holder(el) {
        // the field's own block: the nearest box around it that also holds its label
        for (var n = el.parentElement; n && n !== document.body; n = n.parentElement) {
            if (n.querySelector('label, .a-label, .qli-lbl')) return n;
        }
        return el.parentElement;
    }
    function filled(el) {
        if (el.classList.contains('dash-dropdown')) return !el.querySelector('.dash-dropdown-placeholder');
        if (el.getAttribute('contenteditable') === 'true') return (el.innerText || '').replace(/\s+/g, '').length >= 20;
        if (el.matches('[role="radiogroup"], .form-check-group') || el.querySelector('input[type="radio"]')) {
            return !!el.querySelector('input[type="radio"]:checked');
        }
        var v = (el.value || '').trim();
        return v !== '' && (!el.checkValidity || el.checkValidity());
    }
    function snapshot(el) {
        if (el.classList.contains('dash-dropdown') || el.getAttribute('contenteditable') === 'true') return el.innerText;
        var r = el.querySelector && el.querySelector('input[type="radio"]:checked');
        if (r) return r.value;
        return el.value;
    }
    function stillWrong(el) {
        // a field that shows its own live message (quotation Qty / Unit price) stays red while that message shows
        var own = el.closest('.qli-cell');
        var err = own && own.querySelector('.qli-err');
        return !!(err && err.textContent.trim());
    }
    function clear(el) {
        el.classList.remove('field-missing');
        var m = msgs.get(el);
        if (m) { m.remove(); msgs.delete(el); }
    }
    function mark(el, msg, group) {
        el.classList.add('field-missing');
        el._fmStart = snapshot(el);             // cleared only after the person changes the field
        if (group) el.setAttribute('data-fm-group', group);
        el.setAttribute('aria-invalid', 'true');
        var h = holder(el);
        if (!h || !msg) return;
        var own = h.querySelector('.qli-err');
        if (own && own.textContent.trim()) return;           // the existing message is already under the field
        var m = msgs.get(el);
        if (!m) { m = document.createElement('div'); m.className = 'field-missing-msg'; h.appendChild(m); msgs.set(el, m); }
        m.textContent = msg;
    }
    function apply(marker) {
        var list;
        try { list = JSON.parse(marker.getAttribute('data-fields') || '[]'); } catch (e) { list = []; }
        document.querySelectorAll('.field-missing').forEach(clear);
        var fields = [];
        list.forEach(function (f) {
            var el = control(document.getElementById(f.id));
            if (!el) return;
            mark(el, f.msg, f.group);
            if (fields.indexOf(el) < 0) fields.push(el);
        });
        var modal = marker.closest('.modal');
        var ok = modal && modal.querySelector('[id$="-msg-ok"] .btn-t, #inq-pr-warn-ok .btn-t');
        if (ok && fields.length) ok.textContent = "OK, I'll fix it";
        pending = {marker: marker, fields: fields};
    }
    function windowClosed() {
        if (!pending) return;
        var mk = pending.marker;
        if (mk.isConnected && mk.closest('.modal.show')) return;
        var first = pending.fields.filter(function (el) { return el.isConnected && el.classList.contains('field-missing'); })[0];
        pending = null;
        if (!first) return;
        setTimeout(function () {
            first.scrollIntoView({block: 'center', behavior: 'smooth'});
            try { first.focus({preventScroll: true}); } catch (e) { first.focus(); }
        }, 250);
    }
    function recheck(target) {
        document.querySelectorAll('.field-missing').forEach(function (el) {
            if (target && !(el === target || el.contains(target) || target.contains && target.contains(el))) return;
            if (snapshot(el) === el._fmStart || !filled(el) || stillWrong(el)) return;
            // "the name or the hospital": filling one clears the whole group
            var g = el.getAttribute('data-fm-group');
            var all = g ? document.querySelectorAll('[data-fm-group="' + g + '"]') : [el];
            all.forEach(function (x) { clear(x); x.removeAttribute('aria-invalid'); x.removeAttribute('data-fm-group'); });
        });
    }

    new MutationObserver(function (records) {
        records.forEach(function (r) {
            r.addedNodes.forEach(function (n) {
                if (n.nodeType !== 1) return;
                var mk = n.matches('.field-marks') ? n : n.querySelector('.field-marks');
                if (mk) apply(mk);
            });
        });
        windowClosed();
        // a live message under a field (quotation Qty / Unit price) may have just gone: re-check the marked fields
        if (document.querySelector('.field-missing')) recheck(null);
    }).observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['class']});

    document.addEventListener('input', function (e) { recheck(e.target); }, true);
    document.addEventListener('change', function (e) { recheck(e.target); }, true);
    // lists (dcc.Dropdown) and radio buttons change without an input event in the field itself
    document.addEventListener('click', function () { setTimeout(function () { recheck(null); }, 250); }, true);
    document.addEventListener('keyup', function () { setTimeout(function () { recheck(null); }, 250); }, true);
})();
