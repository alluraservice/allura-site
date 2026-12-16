/* R4-06 (Dec 16 Round 4 UAT): text boxes with the class "auto-grow" get taller as you type, up to a limit,
   then scroll. Used by the Inquiries reply box. Text put in by the site (e.g. "Insert template") is handled by
   the page calling window.alluraAutoGrow(element) after it changes the text. */
(function () {
    function grow(el) {
        if (!el || el.tagName !== 'TEXTAREA') return;
        var min = parseInt(el.style.minHeight || '0', 10) || 0;     // the box's own minimum height
        var max = Math.round(window.innerHeight * 0.6);
        el.style.height = 'auto';
        var h = Math.max(min, Math.min(el.scrollHeight + 2, max));
        el.style.height = h + 'px';
        el.style.overflowY = el.scrollHeight + 2 > max ? 'auto' : 'hidden';
    }
    window.alluraAutoGrow = grow;
    document.addEventListener('input', function (e) {
        if (e.target && e.target.classList && e.target.classList.contains('auto-grow')) grow(e.target);
    });
})();
