/* Live search for admin lists (C-01). Used through admin_ui.search_box(); no page needs its own code.

   Markup (all set by Python):
     <div data-filter-target="#some-list">  <input …>  </div>      the search box, pointing at a list
     #some-list [data-filter-item]                                    one row; its text (or data-search) is searched
     #some-list [data-filter-group]                                   optional: a block of rows (card, section);
                                                                      hidden when none of its rows match. If the
                                                                      group's own data-search matches, all its rows show.
     #some-list [data-filter-empty]                                   optional: shows "No results for …"
   Matching ignores case and accents; every word typed must appear. Lists that Dash redraws (e.g. after a save)
   are filtered again automatically. */
(function () {
    function norm(s) {
        return (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
    }
    function textOf(el) { return norm(el.getAttribute('data-search') || el.textContent); }
    function matches(text, words) { return words.every(function (w) { return text.indexOf(w) !== -1; }); }

    function apply(box) {
        var input = box.querySelector('input');
        var target = document.querySelector(box.getAttribute('data-filter-target'));
        if (!input || !target) return;
        var q = (input.value || '').trim();
        var words = norm(q).split(/\s+/).filter(Boolean);
        var shown = 0;

        target.querySelectorAll('[data-filter-item]').forEach(function (item) {
            var ok = !words.length || matches(textOf(item), words);
            item.hidden = !ok;
            if (ok) shown++;
        });
        target.querySelectorAll('[data-filter-group]').forEach(function (group) {
            var own = group.getAttribute('data-search');
            if (words.length && own && matches(norm(own), words)) {        // the group itself matches: show all of it
                group.hidden = false;
                shown++;                                                   // counts as a result even without rows
                group.querySelectorAll('[data-filter-item]').forEach(function (i) {
                    if (i.hidden) { i.hidden = false; shown++; }
                });
                return;
            }
            var any = group.querySelector('[data-filter-item]:not([hidden])');
            group.hidden = !!words.length && !any;
        });
        var empty = target.querySelector('[data-filter-empty]');
        if (empty) {
            empty.hidden = !words.length || shown > 0;
            var msg = 'No results for “' + q + '”.';
            if (empty.textContent !== msg) empty.textContent = msg;   // only when it changes (no redraw loop)
        }
    }
    function applyAll() { document.querySelectorAll('[data-filter-target]').forEach(apply); }

    document.addEventListener('input', function (e) {
        var box = e.target.closest && e.target.closest('[data-filter-target]');
        if (box) apply(box);
    });
    // Escape clears the search
    document.addEventListener('keydown', function (e) {
        var box = e.key === 'Escape' && e.target.closest && e.target.closest('[data-filter-target]');
        if (box) { e.target.value = ''; apply(box); }
    });
    // Re-apply after Dash redraws a list (debounced)
    var timer = null;
    new MutationObserver(function () {
        clearTimeout(timer);
        timer = setTimeout(applyAll, 60);
    }).observe(document.documentElement, {childList: true, subtree: true});
})();
