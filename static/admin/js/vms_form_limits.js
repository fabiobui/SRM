/*
 * Soglie condivise degli script della scheda fornitore.
 *
 * maxFormFields deve restare sotto settings.DATA_UPLOAD_MAX_NUMBER_FIELDS
 * (verificato da tests/test_limiti_form_fornitore.py): così il controllo
 * del browser scatta sempre prima del 400 del server, che farebbe perdere
 * tutte le modifiche non salvate.
 */
window.vmsFormLimits = {
    // Righe massime per inline (righe già salvate + nuove).
    maxRowsPerInline: 100,
    // Campi massimi inviati con il salvataggio della scheda.
    maxFormFields: 1500
};
