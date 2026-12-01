/*
 * Modifiche non salvate nella scheda fornitore
 * --------------------------------------------
 * Se il form è stato modificato e l'utente clicca un link che cambia pagina
 * (cambio sezione, menu, Storia, ecc.) compare una modale: "Salva e continua"
 * salva la scheda e poi porta alla pagina richiesta (il server legge
 * vms_next_url), "Non salvare" scarta le modifiche e va alla pagina senza
 * salvare nulla. Un click fuori dalla modale la chiude e si resta sulla scheda.
 */
(function () {
    'use strict';

    var IGNORED_FIELDS = /^(csrfmiddlewaretoken|apply_sets_|vms_next_url)/;

    function ready(fn) {
        if (document.readyState !== 'loading') {
            fn();
        } else {
            document.addEventListener('DOMContentLoaded', fn);
        }
    }

    function el(tag, className, text) {
        var node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    function snapshot(form) {
        var parts = [];
        new FormData(form).forEach(function (value, key) {
            if (IGNORED_FIELDS.test(key)) return;
            var text = (typeof File !== 'undefined' && value instanceof File)
                ? 'file:' + value.name + ':' + value.size
                : value;
            parts.push(key + '=' + text);
        });
        return parts.join('&');
    }

    function isNavigation(a, event) {
        if (!a || !a.getAttribute('href')) return false;
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return false;
        var href = a.getAttribute('href');
        if (href.charAt(0) === '#' || /^(javascript|mailto|tel):/i.test(href)) return false;
        if (a.target && a.target !== '_self') return false;
        if (a.hasAttribute('download') || a.hasAttribute('data-toggle') || a.hasAttribute('data-popup')) return false;
        if (a.getAttribute('role') === 'tab') return false;
        if (/(^|[?&])_popup=/.test(href)) return false;
        if (a.closest('.related-widget-wrapper, .vms-unsaved-overlay, .vms-category-sets-overlay')) return false;
        // Stessa pagina con solo un'ancora diversa: nessun cambio di pagina
        var url = new URL(a.href, window.location.href);
        if (url.origin === window.location.origin && url.pathname === window.location.pathname &&
            url.search === window.location.search) return false;
        return true;
    }

    function hiddenInput(form, name, value) {
        var input = form.querySelector('input[name="' + name + '"]');
        if (!input) {
            input = document.createElement('input');
            input.type = 'hidden';
            input.name = name;
            form.appendChild(input);
        }
        input.value = value;
    }

    function submitForm(form) {
        // Come in category_sets_prompt.js: il submit deve partire da un pulsante
        var save = document.querySelector('[name="_save"]') || document.querySelector('[name="_continue"]');
        if (save) {
            save.click();
        } else if (form.requestSubmit) {
            form.requestSubmit();
        }
    }

    function showModal(form, href) {
        var overlay = el('div', 'vms-unsaved-overlay');
        overlay.style.cssText = 'position:fixed;top:0;right:0;bottom:0;left:0;z-index:2100;background:rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;padding:1rem;';
        var box = el('div', 'card');
        box.style.cssText = 'max-width:520px;width:100%;margin:0;';
        box.setAttribute('role', 'dialog');
        var head = el('div', 'card-header');
        head.appendChild(el('h5', 'card-title mb-0', 'Modifiche non salvate'));
        var body = el('div', 'card-body');
        body.appendChild(el('p', 'mb-0', 'In questa sezione ci sono modifiche non salvate. Vuoi salvarle prima di cambiare pagina? Se scegli "Non salvare" verranno perse.'));
        var foot = el('div', 'card-footer text-right');

        function close() { if (overlay.parentNode) overlay.parentNode.removeChild(overlay); }

        var discard = el('button', 'btn btn-sm btn-secondary', 'Non salvare');
        discard.type = 'button';
        discard.addEventListener('click', function () {
            close();
            window.location.href = href;
        });
        var save = el('button', 'btn btn-sm btn-success', 'Salva e continua');
        save.type = 'button';
        save.style.marginLeft = '.5rem';
        save.addEventListener('click', function () {
            close();
            hiddenInput(form, 'vms_next_url', href);
            submitForm(form);
        });
        foot.appendChild(discard);
        foot.appendChild(save);
        box.appendChild(head);
        box.appendChild(body);
        box.appendChild(foot);
        overlay.appendChild(box);
        overlay.addEventListener('click', function (e) { if (e.target === overlay) close(); });
        document.body.appendChild(overlay);
    }

    ready(function () {
        var form = document.getElementById('vendor_form') || document.querySelector('#content-main form');
        if (!form) return;

        // Le altre script (select2, widget) assestano i valori dopo il caricamento:
        // la base di confronto si prende a pagina stabile.
        var baseline = null;
        function takeBaseline() { baseline = snapshot(form); }
        if (document.readyState === 'complete') {
            setTimeout(takeBaseline, 1200);
        } else {
            window.addEventListener('load', function () { setTimeout(takeBaseline, 1200); });
        }

        document.addEventListener('click', function (e) {
            if (baseline === null || !e.target || !e.target.closest) return;
            var a = e.target.closest('a[href]');
            if (!isNavigation(a, e)) return;
            if (snapshot(form) === baseline) return;
            e.preventDefault();
            e.stopPropagation();
            showModal(form, a.href);
        }, true);
    });
})();
