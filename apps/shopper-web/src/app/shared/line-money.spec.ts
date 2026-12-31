import cases from '../../../../api/tests/unit/line_money.json';
import discounts from '../../../../api/tests/unit/discount_vat.json';
import { lineTotals, suggestedPrice, vatAfterDiscount } from './line-money';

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

describe('suggestedPrice', () => {
  it('adds a percentage or an amount to the cost', () => {
    expect(suggestedPrice(80, 'percent', '12.5')).toBe(90);
    expect(suggestedPrice(33.33, 'percent', 10)).toBe(36.66);
    expect(suggestedPrice(80, 'amount', '5')).toBe(85);
  });

  it('suggests nothing without a default profit or a cost', () => {
    expect(suggestedPrice(80, 'none', 5)).toBeNull();
    expect(suggestedPrice(80, undefined, undefined)).toBeNull();
    expect(suggestedPrice(null, 'percent', 10)).toBeNull();
  });
});

describe('vatAfterDiscount', () => {
  for (const c of discounts) {
    it(`meets the shared case: ${c.name}`, () => {
      const lines = c.lines.map((l) => ({ value: lineTotals(l.qty, l.unit_price).line, vatPct: l.vat_rate_pct }));
      expect(vatAfterDiscount(lines, Number(c.discount))).toEqual(
        c.lines.map((l) => ({ share: Number(l.share), vat: Number(l.vat) })),
      );
    });
  }
});

describe('prices with their VAT inside', () => {
  it('adds nothing on top and shows the VAT that is in the line', () => {
    expect(lineTotals(1, 115, 15, 2, 2, true)).toEqual({ line: 115, vat: 15, rounding: 0, total: 115 });
    expect(lineTotals(3, '33.33', '7.5', 2, 0, true)).toEqual({ line: 99.99, vat: 6.98, rounding: 0.01, total: 100 });
  });

  it('takes the VAT from what is left after the discount', () => {
    expect(vatAfterDiscount([{ value: 100, vatPct: 15 }, { value: 25, vatPct: 15 }], 12.5, true)).toEqual([
      { share: 10, vat: 11.74 },
      { share: 2.5, vat: 2.93 },
    ]);
  });
});
