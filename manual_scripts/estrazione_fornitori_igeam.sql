-- Estrazione fornitori con sezione Igeam (AIDEV-258), solo lettura (MySQL).
-- Una riga per fornitore: ragione sociale, codice/i Embyon del conto Igeam,
-- email di contatto e email degli utenti di gestione (primario e secondari
-- in colonne separate). Da lanciare sul DB e da esportare in Excel.
SELECT
    v.name AS ragione_sociale,
    (
        SELECT GROUP_CONCAT(DISTINCT a.account_code ORDER BY a.account_code SEPARATOR ', ')
        FROM vendors_vendorcompanyaccount a
        WHERE a.section_id = vc.id
    ) AS codice_embyon_igeam,
    v.email AS email_contatto,
    mu.email AS email_utente_gestione_primario,
    (
        SELECT GROUP_CONCAT(DISTINCT su.email ORDER BY su.email SEPARATOR ', ')
        FROM vendors_vendor_secondary_managers sm
        JOIN users_user su ON su.id = sm.user_id
        WHERE sm.vendor_id = v.vendor_code
    ) AS email_utenti_gestione_secondari
FROM vendors_vendor v
JOIN vendors_vendorcompany vc
    ON vc.vendor_id = v.vendor_code AND vc.company_id = 'IGEAM'
LEFT JOIN users_user mu ON mu.id = v.managed_by_id
ORDER BY v.name;
