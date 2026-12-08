/*
 * One-page printing for the Reports & Analytics page (Dec 8 feedback).
 *
 * The report on the screen is never changed. "Print report" (and Ctrl+P on that page) makes a print-only copy
 * of the report (#report-print-copy) off-screen, at the desktop layout, and scales the copy down so it fits ONE
 * page on the smallest common office paper: the printable area of Letter (8.5 × 11 in) is the shortest and the
 * one of A4 (210 × 297 mm) the narrowest, so the copy fits inside 194 × 263 mm and stays on one page on Letter,
 * A4, Legal or anything larger. Only the copy is printed (06_report.css hides the rest of the page in print).
 * The charts in the copy are the same pictures as on the screen, so nothing is redrawn.
 * Dash loads every .js file in /assets automatically.
 */
(function () {
    var MM = 96 / 25.4;                      // CSS px per mm
    var PAGE_W = 194 * MM;                   // narrowest printable width (A4 210 mm minus 8 mm margins)
    var PAGE_H = 263 * MM - 6;               // shortest printable height (Letter 279 mm minus 8 mm margins), small safety gap
    var LAYOUT_W = 1060;                     // the copy is laid out at this width, so it always has the desktop grid

    function sheet() { return document.querySelector('.report-sheet'); }

    function removeCopy() {
        var old = document.getElementById('report-print-copy');
        if (old) { old.parentNode.removeChild(old); }
        document.body.classList.remove('has-report-copy');
    }

    // The copy's ids get a suffix (and the chart references to them follow), so they never clash with the page
    function renameIds(root) {
        var map = {};
        root.querySelectorAll('[id]').forEach(function (el) { map[el.id] = el.id + '-print'; el.id = map[el.id]; });
        var ids = Object.keys(map);
        if (!ids.length) { return; }
        root.querySelectorAll('*').forEach(function (el) {
            Array.prototype.forEach.call(el.attributes, function (a) {
                if (a.value.indexOf('#') < 0) { return; }
                var v = a.value.replace(/url\(\s*['"]?#([^'")\s]+)['"]?\s*\)/g, function (m, id) {
                    return map[id] ? 'url(#' + map[id] + ')' : m;
                });
                if ((a.name === 'href' || a.name === 'xlink:href') && v.charAt(0) === '#' && map[v.slice(1)]) { v = '#' + map[v.slice(1)]; }
                if (v !== a.value) { el.setAttribute(a.name, v); }
            });
        });
    }

    function buildCopy() {
        var src = sheet();
        if (!src) { return null; }
        removeCopy();
        var wrap = document.createElement('div');
        wrap.id = 'report-print-copy';
        var copy = src.cloneNode(true);
        copy.classList.add('report-sheet-print');
        renameIds(copy);
        wrap.appendChild(copy);
        document.body.appendChild(wrap);
        document.body.classList.add('has-report-copy');

        var w = Math.max(LAYOUT_W, src.offsetWidth);
        copy.style.width = w + 'px';
        var h = copy.offsetHeight;
        var z = Math.min(1, PAGE_W / w, PAGE_H / h);
        copy.style.transform = 'scale(' + z.toFixed(4) + ')';
        wrap.style.width = Math.floor(w * z) + 'px';
        wrap.style.height = Math.floor(h * z) + 'px';
        return wrap;
    }

    window.alluraPrintReport = function () {
        if (!buildCopy()) { window.print(); return; }
        setTimeout(function () { window.print(); }, 60);
    };

    // Ctrl+P / the browser's print menu on the report page: the same one-page copy
    window.addEventListener('beforeprint', function () {
        if (sheet() && !document.getElementById('report-print-copy')) { buildCopy(); }
    });
    window.addEventListener('afterprint', function () { setTimeout(removeCopy, 100); });
})();
