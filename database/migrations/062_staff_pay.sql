-- 062: staff contact details and salary; a pay payment is an expense row that names the person (R3).
BEGIN;

ALTER TABLE tenant_data.staff
    ADD COLUMN IF NOT EXISTS phone TEXT,
    ADD COLUMN IF NOT EXISTS email TEXT,
    ADD COLUMN IF NOT EXISTS address TEXT,
    ADD COLUMN IF NOT EXISTS joined_on DATE,
    ADD COLUMN IF NOT EXISTS emergency_contact TEXT,
    ADD COLUMN IF NOT EXISTS monthly_salary NUMERIC(18,4);

ALTER TABLE tenant_data.expenses
    ADD COLUMN IF NOT EXISTS paid_staff_id UUID,
    ADD COLUMN IF NOT EXISTS pay_month DATE,
    ADD COLUMN IF NOT EXISTS pay_kind TEXT;

ALTER TABLE tenant_data.staff DROP CONSTRAINT IF EXISTS staff_salary_not_negative;
ALTER TABLE tenant_data.staff ADD CONSTRAINT staff_salary_not_negative CHECK (monthly_salary >= 0);

ALTER TABLE tenant_data.expenses DROP CONSTRAINT IF EXISTS expenses_paid_staff_fk;
ALTER TABLE tenant_data.expenses ADD CONSTRAINT expenses_paid_staff_fk
    FOREIGN KEY (tenant_id, paid_staff_id) REFERENCES tenant_data.staff (tenant_id, id);

-- All three or none: a payment names the person, the month (its first day) and the kind.
ALTER TABLE tenant_data.expenses DROP CONSTRAINT IF EXISTS expenses_pay_complete;
ALTER TABLE tenant_data.expenses ADD CONSTRAINT expenses_pay_complete CHECK (
    num_nulls(paid_staff_id, pay_month, pay_kind) = 3
    OR (num_nulls(paid_staff_id, pay_month, pay_kind) = 0
        AND pay_kind IN ('salary', 'advance')
        AND EXTRACT(DAY FROM pay_month) = 1)
);

CREATE INDEX IF NOT EXISTS expenses_pay_month_idx
    ON tenant_data.expenses (tenant_id, pay_month, paid_staff_id) WHERE paid_staff_id IS NOT NULL;

COMMIT;
