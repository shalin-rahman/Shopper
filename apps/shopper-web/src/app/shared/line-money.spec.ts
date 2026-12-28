import cases from '../../../../api/tests/unit/line_money.json';
import { lineTotals } from './line-money';

interface Case { qty: string; unit_price: string; vat_rate_pct: string; decimals?: number; amount: string; vat: string }

describe('lineTotals', () => {
  for (const c of cases as Case[]) {
    it(`${c.qty} x ${c.unit_price}, VAT ${c.vat_rate_pct}%, ${c.decimals ?? 2} decimals`, () => {
      for (const as of [String, Number]) {
        const made = lineTotals(as(c.qty), as(c.unit_price), as(c.vat_rate_pct), c.decimals);
        expect([made.line, made.vat]).toEqual([Number(c.amount), Number(c.vat)]);
      }
    });
  }

  it('rounds the bill up or down and says by how much', () => {
    expect(lineTotals(1, 34.27, 0, 2, 0)).toEqual({ line: 34.27, vat: 0, rounding: -0.27, total: 34 });
    expect(lineTotals(1, 34.27, 7.5, 0, 0)).toEqual({ line: 34, vat: 2.55, rounding: 0.45, total: 37 });
    expect(lineTotals(1, 34.27, 0, 2, 1)).toEqual({ line: 34.27, vat: 0, rounding: 0.03, total: 34.3 });
    expect(lineTotals(1, 34.27).rounding).toBe(0);
  });
});
