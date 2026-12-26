export interface Shift {
  id: string;
  branch_name: string | null;
  staff_name: string | null;
  opened_at: string;
  opening_cash: string;
  closed_at: string | null;
  counted_cash: string | null;
  expected_cash: string;
  difference: string | null;
  note: string | null;
  changed_after_close: boolean;
  late_expected_cash: string | null;
  late_difference: string | null;
  cash: Record<CashLine, string>;
}

export const CASH_LINES = [
  'received', 'moved_in', 'refunded', 'expenses', 'purchases', 'supplier_payments', 'moved_out',
] as const;
export type CashLine = (typeof CASH_LINES)[number];

export interface DayEndRow {
  branch_id: string | null;
  branch_name: string | null;
  staff_id: string | null;
  staff_name: string | null;
  sales_count: number;
  sales: string;
  returns: string;
  discount: string;
  due: string;
  methods: Record<string, string>;
  expected: string | null;
  counted: string | null;
  difference: string | null;
  open_shifts: number;
  changed_after_close: boolean;
}

export interface DayEnd {
  day: string;
  cashiers: DayEndRow[];
  branches: DayEndRow[];
  total: DayEndRow;
}
