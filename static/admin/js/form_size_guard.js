/*
 * Blocca il salvataggio della scheda fornitore se il form ha troppi campi.
 * Oltre il limite il server risponde 400 e le modifiche andrebbero perse:
 * qui l'invio viene fermato e la pagina resta com'è, così l'utente può
 * togliere righe o salvare a tranche senza perdere nulla.
 */
(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', function () {
        var form = document.getElementById('vendor_form') ||
                   document.querySelector('#content-main form');
        if (!form) return;

        var limits = window.vmsFormLimits || {};
        var maxFields = limits.maxFormFields || 1500;

        // Capturing: gira prima degli altri handler di submit.
        form.addEventListener('submit', function (e) {
            var count = 0;
            new FormData(form).forEach(function () { count += 1; });
            if (count <= maxFields) return;

            e.preventDefault();
            e.stopImmediatePropagation();
            window.alert(
                'La scheda ha troppe righe da salvare in una volta ' +
                '(' + count + ' campi, massimo ' + maxFields + ').\n\n' +
                'Non è stato salvato nulla e le tue modifiche sono ancora ' +
                'nella pagina: elimina con il cestino le righe non ' +
                'necessarie oppure salva a gruppi più piccoli.'
            );
        }, true);
    });
})();
