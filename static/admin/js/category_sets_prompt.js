/*
 * Proposta dei set alla scelta di una classificazione
 * ----------------------------------------------------
 * Quando nella scheda fornitore (anche in creazione) si aggiunge una
 * classificazione, principale o aggiuntiva, compare una modale con i set
 * documentali, di requisiti e di servizi collegati e un menu per scegliere la
 * sezione (Comune o una società del fornitore) in cui applicarli.
 * Alla conferma la scheda viene salvata e il server applica i set alla
 * sezione scelta, senza duplicare le voci già presenti (vedi
 * VendorAdmin._apply_requested_sets).
 */
(function () {
    'use strict';

    var KINDS = [
        { key: 'document_sets', title: 'Documenti', items: 'document_types' },
        { key: 'competence_sets', title: 'Requisiti professionali', items: 'items' },
        { key: 'service_sets', title: 'Servizi', items: 'items' }
    ];
    var COMMON = 'COMUNE';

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

    function selectedIds(select) {
        var ids = [];
        for (var i = 0; i < select.options.length; i++) {
            if (select.options[i].selected && select.options[i].value) {
                ids.push(select.options[i].value);
            }
        }
        return ids;
    }

    function vendorPk() {
        var m = window.location.pathname.match(/\/vendors\/vendor\/([^/]+)\/change/);
        return m && m[1] !== 'add' ? decodeURIComponent(m[1]) : null;
    }

    function endpointFor(ids) {
        var m = window.location.pathname.match(/^(.*\/vendors\/vendor\/)/);
        if (!m) return null;
        var url = m[1] + 'category-sets/?categories=' + encodeURIComponent(ids.join(','));
        var pk = vendorPk();
        return pk ? url + '&vendor=' + encodeURIComponent(pk) : url;
    }

    // Sezioni tra cui scegliere. In modifica le dà il server (solo quelle del
    // fornitore e modificabili dall'utente); in creazione: Comune e la società
    // scelta nel form, che il salvataggio creerà.
    function sectionsFor(data) {
        if (vendorPk()) return data.sections || [];
        var list = [{ code: COMMON, label: 'Comune' }];
        var initial = document.getElementById('id_initial_company');
        if (initial && initial.value) {
            var opt = initial.options[initial.selectedIndex];
            list.push({ code: initial.value, label: opt ? opt.textContent.trim() : initial.value });
        }
        return list;
    }

    function openModal(body, buttons) {
        var overlay = el('div', 'vms-category-sets-overlay');
        overlay.style.cssText = 'position:fixed;top:0;right:0;bottom:0;left:0;z-index:2000;background:rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;padding:1rem;';
        var box = el('div', 'card');
        box.style.cssText = 'max-width:640px;width:100%;max-height:85vh;overflow:auto;margin:0;';
        box.setAttribute('role', 'dialog');
        var head = el('div', 'card-header');
        head.appendChild(el('h5', 'card-title mb-0', 'Applicare i set della classificazione?'));
        var content = el('div', 'card-body');
        content.appendChild(body);
        var foot = el('div', 'card-footer text-right');
        buttons.forEach(function (b) {
            var btn = el('button', 'btn btn-sm ' + b.className, b.label);
            btn.type = 'button';
            btn.style.marginLeft = '.5rem';
            btn.addEventListener('click', function () {
                document.body.removeChild(overlay);
                if (b.onClick) b.onClick();
            });
            foot.appendChild(btn);
        });
        box.appendChild(head);
        box.appendChild(content);
        box.appendChild(foot);
        overlay.appendChild(box);
        document.body.appendChild(overlay);
    }

    function uniqueCount(sets, itemsKey) {
        var seen = {}, n = 0;
        sets.forEach(function (s) {
            (s[itemsKey] || []).forEach(function (item) {
                if (!seen[item.id]) { seen[item.id] = true; n += 1; }
            });
        });
        return n;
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

    // Salva la scheda con lo stesso pulsante dell'utente: lo script di
    // vendor_form_guard.js accetta solo i submit partiti da un pulsante.
    function submitForm(form) {
        var save = document.querySelector('[name="_save"]') || document.querySelector('[name="_continue"]');
        if (save) {
            save.click();
        } else if (form.requestSubmit) {
            form.requestSubmit();
        }
    }

    function propose(form, data, ids) {
        var body = el('div');
        body.appendChild(el('p', '', 'La classificazione scelta ha dei set associati. Vuoi aggiungerli al fornitore? Le voci già presenti non vengono duplicate.'));
        var any = false;
        KINDS.forEach(function (kind) {
            var sets = data[kind.key] || [];
            if (!sets.length) return;
            any = true;
            body.appendChild(el('h6', 'mt-3 mb-1', kind.title + ' (' + uniqueCount(sets, kind.items) + ' voci distinte)'));
            var list = el('ul', 'mb-0');
            sets.forEach(function (s) {
                list.appendChild(el('li', '', s.name + ' — ' + (s[kind.items] || []).length + ' voci'));
            });
            body.appendChild(list);
        });
        if (!any) return;

        var sections = sectionsFor(data);
        var select = el('select', 'form-control d-inline-block');
        select.style.width = 'auto';
        var current = (new URLSearchParams(window.location.search).get('sezione') || COMMON).toUpperCase();
        sections.forEach(function (s) {
            var opt = el('option', '', s.label);
            opt.value = s.code;
            if (s.code === current) opt.selected = true;
            select.appendChild(opt);
        });
        var row = el('div', 'mt-3');
        var label = el('label', 'mr-2 font-weight-bold', 'Applica nella sezione:');
        row.appendChild(label);
        row.appendChild(select);
        body.appendChild(row);
        body.appendChild(el('p', 'text-muted small mt-2 mb-0', 'Confermando la scheda viene salvata e i set vengono applicati e salvati subito.'));

        var buttons = [{ label: 'No, grazie', className: 'btn-secondary' }];
        if (sections.length) {
            buttons.push({
                label: 'Applica e salva',
                className: 'btn-info',
                onClick: function () {
                    hiddenInput(form, 'apply_sets_section', select.value);
                    hiddenInput(form, 'apply_sets_categories', ids.join(','));
                    submitForm(form);
                }
            });
        } else {
            body.appendChild(el('p', 'text-danger mt-2 mb-0', 'Nessuna sezione modificabile: i set non possono essere applicati.'));
        }
        openModal(body, buttons);
    }

    ready(function () {
        var main = document.querySelector('select[name="category"]');
        var extra = document.querySelector('select[name="additional_categories"]');
        var selects = [main, extra].filter(Boolean);
        if (!selects.length) return;
        var form = (main || extra).form;
        if (!form) return;

        var known = {};
        selects.forEach(function (s) {
            selectedIds(s).forEach(function (id) { known[id] = true; });
        });

        function check() {
            var current = {}, added = [];
            selects.forEach(function (s) {
                selectedIds(s).forEach(function (id) { current[id] = true; });
            });
            Object.keys(current).forEach(function (id) {
                if (!known[id]) added.push(id);
            });
            known = current;
            if (!added.length) return;

            var url = endpointFor(added);
            if (!url) return;
            fetch(url, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
                .then(function (r) { return r.ok ? r.json() : null; })
                .then(function (data) {
                    if (data) propose(form, data, added);
                })
                .catch(function () { /* la proposta è opzionale: nessun blocco */ });
        }

        // Nell'admin convivono due copie di jQuery (vedi set_applier_base.js):
        // select2 notifica il change solo alla copia che lo ha creato, quindi
        // ascoltiamo su entrambe. `known` rende innocui i doppi eventi.
        var instances = [];
        var dj = window.django && window.django.jQuery;
        if (typeof dj === 'function') instances.push(dj);
        if (typeof window.jQuery === 'function' && window.jQuery !== dj) instances.push(window.jQuery);
        selects.forEach(function (s) {
            instances.forEach(function (jq) { jq(s).on('change', check); });
            s.addEventListener('change', check);
        });
    });
})();
