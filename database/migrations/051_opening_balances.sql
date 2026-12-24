-- database/migrations/051_opening_balances.sql
-- One opening entry for each shop that worked before the ledger was complete (049, 050): stock, what
-- customers owe, what the shop owes suppliers and customer advances get the value of their own records,
-- against Equity (3000). The owner enters cash, bank and wallet in the app; accounts.opening_as_of
-- keeps the day they were entered for.
-- Back up and stop the API first: a sale made meanwhile could be counted twice.
-- Safe to rerun: a shop that has an opening entry is skipped.

BEGIN;

-- A role that row-level security would filter gets an error here, not a false "nothing to open".
SET LOCAL row_security = off;

ALTER TABLE tenant_data.accounts ADD COLUMN IF NOT EXISTS opening_as_of DATE;

-- Collections before 049 posted only their credit. Give each day of such lines its other side, or the
-- books as a whole would never balance.
INSERT INTO tenant_data.ledger_entries (
    tenant_id, entry_date, branch_id, account_code, debit, credit, description, reference_type, reference_id
)
SELECT tenant_id, entry_date, branch_id, '3000', GREATEST(-net, 0), GREATEST(net, 0),
       'Other side of older entries', 'legacy', tenant_id
FROM (
    SELECT tenant_id, entry_date, branch_id, SUM(COALESCE(debit, 0) - COALESCE(credit, 0)) AS net
    FROM tenant_data.ledger_entries
    WHERE journal_id IS NULL
    GROUP BY tenant_id, entry_date, branch_id
) one_sided
WHERE net <> 0;

-- What each account should hold, as debit less credit.
WITH targets AS (
    SELECT tenant_id, '1200' AS code, quantity_remaining * unit_cost AS amount
    FROM tenant_data.cost_layers
    UNION ALL
    SELECT tenant_id, '1100', total_amount - amount_paid
    FROM tenant_data.invoices
    WHERE status NOT IN ('draft', 'cancelled')
    UNION ALL
    -- Collections not yet tied to an invoice.
    SELECT tenant_id, '1100', -amount
    FROM tenant_data.customer_collections
    UNION ALL
    SELECT tenant_id, '1100', amount
    FROM tenant_data.invoice_settlements
    WHERE collection_id IS NOT NULL AND status = 'completed'
    UNION ALL
    SELECT tenant_id, '2100', -total_amount
    FROM tenant_data.purchase_orders
    WHERE status = 'received'
    UNION ALL
    SELECT tenant_id, '2100', amount
    FROM tenant_data.supplier_payments
    UNION ALL
    -- Money held for a cancelled invoice, or paid online without one.
    SELECT tenant_id, '2300', -amount_paid
    FROM tenant_data.invoices
    WHERE status = 'cancelled'
    UNION ALL
    SELECT tenant_id, '2300', -amount
    FROM tenant_data.payments
    WHERE invoice_id IS NULL AND status = 'completed' AND upper(currency) = 'BDT'
    UNION ALL
    SELECT r.tenant_id, '2300', r.amount
    FROM tenant_data.payment_refunds r
    JOIN tenant_data.payments p ON p.tenant_id = r.tenant_id AND p.id = r.payment_id
    WHERE p.invoice_id IS NULL AND p.status = 'completed' AND upper(p.currency) = 'BDT'
),
wanted AS (
    SELECT tenant_id, code, ROUND(SUM(amount), 4) AS amount FROM targets GROUP BY tenant_id, code
),
booked AS (
    SELECT tenant_id, account_code AS code, SUM(COALESCE(debit, 0) - COALESCE(credit, 0)) AS amount
    FROM tenant_data.ledger_entries
    WHERE account_code IN ('1100', '1200', '2100', '2300')
    GROUP BY tenant_id, account_code
),
changes AS (
    SELECT tenant_id, code, COALESCE(w.amount, 0) - COALESCE(b.amount, 0) AS net
    FROM wanted w
    FULL JOIN booked b USING (tenant_id, code)
    WHERE tenant_id NOT IN (
        SELECT o.tenant_id FROM tenant_data.ledger_entries o WHERE o.reference_type = 'opening'
    )
),
journals AS MATERIALIZED (
    SELECT tenant_id, uuid_generate_v4() AS journal_id FROM changes WHERE net <> 0 GROUP BY tenant_id
),
lines AS (
    SELECT tenant_id, code, net FROM changes
    UNION ALL
    SELECT tenant_id, '3000', -SUM(net) FROM changes GROUP BY tenant_id
)
INSERT INTO tenant_data.ledger_entries (
    tenant_id, journal_id, entry_date, branch_id, account_code, debit, credit, description,
    reference_type, reference_id
)
SELECT l.tenant_id, j.journal_id, (now() AT TIME ZONE 'Asia/Dhaka')::date, b.id, l.code,
       GREATEST(l.net, 0), GREATEST(-l.net, 0), 'Opening balance', 'opening', l.tenant_id
FROM lines l
JOIN journals j ON j.tenant_id = l.tenant_id
LEFT JOIN tenant_data.branches b ON b.tenant_id = l.tenant_id AND b.is_main
WHERE l.net <> 0;

-- The stored balances follow the lines, whatever changed them before.
UPDATE tenant_data.accounts a
SET current_balance = s.net
FROM (
    SELECT c.id, COALESCE(SUM(COALESCE(l.debit, 0) - COALESCE(l.credit, 0)), 0) AS net
    FROM tenant_data.accounts c
    LEFT JOIN tenant_data.ledger_entries l ON l.tenant_id = c.tenant_id AND l.account_code = c.code
    GROUP BY c.id
) s
WHERE s.id = a.id AND a.current_balance <> s.net;

COMMIT;
