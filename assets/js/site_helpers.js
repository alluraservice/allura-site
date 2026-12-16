/* Small page helpers.
   - /home?login=1 (where signed-out visitors to /admin are sent) opens the Login pop-up automatically.
   Dash loads every .js file in /assets automatically. */
(function () {
    function openLoginIfAsked() {
        if (!/[?&]login=1\b/.test(window.location.search)) return;
        var tries = 0;
        var timer = setInterval(function () {
            var btn = document.getElementById('btn-open-login-modal');
            if (btn) {
                clearInterval(timer);
                btn.click();
                if (window.history && window.history.replaceState) {
                    window.history.replaceState(null, '', window.location.pathname);
                }
            } else if (++tries > 40) {
                clearInterval(timer);
            }
        }, 150);
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', openLoginIfAsked);
    } else {
        openLoginIfAsked();
    }
})();

// Wait for Dash components to mount on page changes
const observeCarousel = () => {
    const observer = new MutationObserver(() => {
        const scrollContainer = document.querySelector('.cards-scroll-container');
        const prevBtn = document.querySelector('.carousel-btn-left');
        const nextBtn = document.querySelector('.carousel-btn-right');

        if (scrollContainer && prevBtn && nextBtn && !scrollContainer.dataset.navAttached) {
            scrollContainer.dataset.navAttached = "true";

            function updateNavButtons() {
                const scrollLeft = scrollContainer.scrollLeft;
                const maxScrollLeft = scrollContainer.scrollWidth - scrollContainer.clientWidth;

                // Hide left button at start
                if (scrollLeft <= 1) {
                    prevBtn.classList.add('hidden');
                } else {
                    prevBtn.classList.remove('hidden');
                }

                // Hide right button at end
                if (scrollLeft >= maxScrollLeft - 1) {
                    nextBtn.classList.add('hidden');
                } else {
                    nextBtn.classList.remove('hidden');
                }
            }

            // Click event listeners to scroll and update button visibility
            nextBtn.addEventListener('click', () => {
                scrollContainer.scrollBy({ left: 280, behavior: 'smooth' });
                setTimeout(updateNavButtons, 300); // Sync visibility after animation
            });

            prevBtn.addEventListener('click', () => {
                scrollContainer.scrollBy({ left: -280, behavior: 'smooth' });
                setTimeout(updateNavButtons, 300); // Sync visibility after animation
            });

            // Listen for manual scroll & window resize events
            scrollContainer.addEventListener('scroll', updateNavButtons);
            window.addEventListener('resize', updateNavButtons);

            // Initial check on load
            updateNavButtons();
        }
    });

    observer.observe(document.body, { childList: true, subtree: true });
};

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', observeCarousel);
} else {
    observeCarousel();
}

/* Allura Bot open / close.
   Opened by the navbar Allura Bot icon (#open_allubot_btn, toggles) and the
   "Chat with Allura Bot" button on Home (#home_open_chatbot_btn, always opens).
   Done in the browser so it works on every page without extra callbacks. */
(function () {
    function panel() { return document.getElementById('allubot-panel'); }

    function setOpen(open) {
        var p = panel();
        if (!p) { return; }
        p.classList.toggle('open', open);
        p.setAttribute('aria-hidden', open ? 'false' : 'true');
        if (open) {
            setTimeout(function () {
                var box = document.getElementById('allubot-messages');
                if (box) { box.scrollTop = box.scrollHeight; }
            }, 180);
        }
    }

    document.addEventListener('click', function (e) {
        var opener = e.target.closest('#open_allubot_btn, #home_open_chatbot_btn');
        if (opener) {
            e.preventDefault();
            var p = panel();
            var isOpen = p && p.classList.contains('open');
            setOpen(opener.id === 'open_allubot_btn' ? !isOpen : true);
            return;
        }
        if (e.target.closest('#allubot-close')) {
            setOpen(false);
            return;
        }
        // Following a link inside the chat on a phone: close so the page is visible
        if (e.target.closest('.allubot-link') && window.matchMedia('(max-width: 599px)').matches) {
            setOpen(false);
        }
    });

    document.addEventListener('keydown', function (e) {
        var p = panel();
        if (e.key === 'Escape' && p && p.classList.contains('open')) { setOpen(false); }
    });
})();

/* Scroll reveal (Nov 20, 2026): on public pages, sections and cards fade up as they come into view.
   Styles are in 10_motion.css. Skipped when the visitor's device asks for reduced motion. */
(function () {
    if (!('IntersectionObserver' in window)) { return; }
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }

    var SELECTOR = [
        '.site-shell .site-section-head',
        '.site-shell .a-card',
        '.site-shell .section-card',
        '.site-shell .category-card',
        '.site-shell .item-tile',
        '.site-shell .tl-item',
        '.site-shell .stat',
        '.site-shell .leader'
    ].join(', ');

    var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) { return; }
            var el = entry.target;
            el.classList.add('is-in');
            io.unobserve(el);
            // Once it has arrived, hand the element back to its normal hover effects
            setTimeout(function () {
                el.classList.remove('reveal', 'is-in');
                el.style.removeProperty('--reveal-delay');
            }, 1100);
        });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    function scan() {
        document.querySelectorAll(SELECTOR).forEach(function (el) {
            if (el.dataset.revealed) { return; }
            if (el.closest('.cards-scroll-container, .modal, .reveal')) { return; }   // carousels, pop-ups, nested
            el.dataset.revealed = '1';
            // Cards in the same row arrive one after another
            var siblings = el.parentElement ? Array.prototype.filter.call(el.parentElement.children, function (c) {
                return c.matches(SELECTOR);
            }) : [];
            var i = Math.max(0, siblings.indexOf(el));
            el.style.setProperty('--reveal-delay', (Math.min(i, 5) * 80) + 'ms');
            el.classList.add('reveal');
            io.observe(el);
        });
    }

    var timer = null;
    new MutationObserver(function () {
        clearTimeout(timer);
        timer = setTimeout(scan, 50);
    }).observe(document.body, { childList: true, subtree: true });
    scan();
})();

// Show / hide password (Dec 14 request). The eye button comes from site_ui.password_field(); one listener for
// the whole page, so it also works for boxes Dash draws later (Login pop-up, My account, Reset password).
(function () {
    document.addEventListener('click', function (e) {
        var btn = e.target.closest && e.target.closest('[data-pw-toggle]');
        if (!btn) return;
        var input = btn.parentNode && btn.parentNode.querySelector('input');
        if (!input) return;
        var show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        var label = show ? 'Hide password' : 'Show password';
        btn.setAttribute('aria-pressed', show ? 'true' : 'false');
        btn.setAttribute('aria-label', label);
        btn.setAttribute('title', label);
        var ico = btn.querySelector('.btn-i');
        if (ico) ico.style.setProperty('--i', "url('/assets/icons/" + (show ? 'eye_off' : 'eye') + ".svg')");
        // keep the cursor where it was so the user can keep typing
        var pos = input.value.length;
        input.focus();
        try { input.setSelectionRange(pos, pos); } catch (err) { /* some input types refuse */ }
    });
})();

// Top bar menus (A1 search, A2 Products menu, phone menu; Dec 16). Each button with data-nav-toggle="<panel id>"
// opens or closes that panel; only one is open at a time. Esc or a click outside closes it (Esc puts the focus back
// on its button); choosing a link inside closes it. On desktop the Products menu also opens on hover (CSS,
// 02_layouts.css). The navbar is redrawn on every page, so the listeners are on the document.
(function () {
    function panels() { return document.querySelectorAll('[data-nav-toggle]'); }
    function setOpen(btn, open) {
        var panel = document.getElementById(btn.getAttribute('data-nav-toggle'));
        if (!panel) return;
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
        panel.classList.toggle('open', open);
        if (btn.parentNode) btn.parentNode.classList.toggle('is-open', open);
    }
    function closeAll(except) {
        panels().forEach(function (b) { if (b !== except && b.getAttribute('aria-expanded') === 'true') setOpen(b, false); });
    }
    document.addEventListener('click', function (e) {
        var btn = e.target.closest && e.target.closest('[data-nav-toggle]');
        if (btn) {
            e.preventDefault();
            var open = btn.getAttribute('aria-expanded') !== 'true';
            closeAll(btn);
            setOpen(btn, open);
            if (open) {
                var panel = document.getElementById(btn.getAttribute('data-nav-toggle'));
                var field = panel && panel.querySelector('input[type="search"]');
                if (field && btn.id === 'nav-search-toggle') setTimeout(function () { field.focus(); }, 30);
            }
            return;
        }
        var inPanel = e.target.closest && e.target.closest('.nav-dd-panel, .nav-pop');
        if (inPanel) {
            if (e.target.closest('a')) closeAll(null);     // a link was chosen
            return;
        }
        closeAll(null);
    });
    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape') return;
        panels().forEach(function (b) {
            var panel = document.getElementById(b.getAttribute('data-nav-toggle'));
            var hasFocus = panel && panel.contains(document.activeElement);
            if (b.getAttribute('aria-expanded') === 'true' || hasFocus) {
                setOpen(b, false);
                if (hasFocus || document.activeElement === b) b.focus();
                if (panel && panel.contains(document.activeElement)) document.activeElement.blur();
            }
        });
    });
    // Tabbing out of an open menu closes it
    document.addEventListener('focusout', function (e) {
        var host = e.target.closest && e.target.closest('.nav-dd, .nav-search, .nav-phone');
        if (!host) return;
        setTimeout(function () {
            if (host.contains(document.activeElement)) return;
            var b = host.querySelector('[data-nav-toggle]');
            if (b && b.getAttribute('aria-expanded') === 'true' && document.activeElement !== document.body) setOpen(b, false);
        }, 0);
    });
    // An empty search does nothing (instead of opening a results page with nothing to show)
    document.addEventListener('submit', function (e) {
        var f = e.target;
        if (f && f.getAttribute('action') === '/search') {
            var q = f.querySelector('input[name="q"]');
            if (q && !q.value.trim()) { e.preventDefault(); q.focus(); }
        }
        // The sign-in form is a real <form> only so the browser offers to save the password; Dash signs in,
        // so the browser must never submit it itself (D15-05: replaces action="javascript:void(0)")
        if (f && f.id === 'signin-form') { e.preventDefault(); }
    });
})();

/* R4-03 (Dec 16 Round 4 UAT): an open product page shows the latest catalog.
   The site is one page that draws each address with Dash, so a page already open in a tab kept what it showed when
   it was opened: switching back to the tab, using Back, or clicking a link to the page you are on did not read the
   database again. In those three cases this bumps the "page-wake" value, and the product list and product page
   re-read their items (pages with forms are not redrawn, so nothing typed is lost). */
(function () {
    var hiddenAt = 0;
    function wake() {
        if (window.dash_clientside && window.dash_clientside.set_props) {
            window.dash_clientside.set_props('page-wake', {data: Date.now()});
        }
    }
    document.addEventListener('visibilitychange', function () {
        if (document.visibilityState === 'hidden') { hiddenAt = Date.now(); return; }
        if (hiddenAt && Date.now() - hiddenAt > 2000) wake();
    });
    window.addEventListener('pageshow', function (e) { if (e.persisted) wake(); });
    document.addEventListener('click', function (e) {
        var a = e.target.closest && e.target.closest('a[href]');
        if (!a || a.target === '_blank') return;
        var url = new URL(a.getAttribute('href'), window.location.href);
        if (url.origin === window.location.origin && url.pathname === window.location.pathname &&
            url.search === window.location.search) {
            setTimeout(wake, 50);
        }
    }, true);
})();
