/**
 * Line and bill amounts by the same rule as the API's `line_money` and `round_bill`: half up, worked out in whole
 * numbers because plain doubles get 1.005 x 1.00 wrong. The cases both must meet are in apps/api/tests/unit/line_money.json.
 */
type Num = number | string;

/** The number as digits and how many of them are decimals. */
function digits(value: Num): [bigint, number] {
  let text = String(value).trim();
  if (/e/i.test(text)) text = Number(value).toFixed(6);
  const [whole, part = ''] = text.split('.');
  return [BigInt(whole + part), part.length];
}

/** `value` with `from` decimals, half up (away from 0) to `to` decimals. */
function round(value: bigint, from: number, to: number): bigint {
  if (from <= to) return value * 10n ** BigInt(to - from);
  const unit = 10n ** BigInt(from - to);
  const size = (value < 0n ? -value : value) * 2n + unit;
  const kept = size / (2n * unit);
  return value < 0n ? -kept : kept;
}

/** a x b in poisha, first rounded to `decimals` places of a taka. */
function times(a: Num, b: Num, decimals: number, shift = 0): bigint {
  const [x, xs] = digits(a);
  const [y, ys] = digits(b);
  return round(x * y, xs + ys + shift, decimals) * 10n ** BigInt(2 - decimals);
}

const taka = (poisha: bigint): number => Number(poisha) / 100;

export interface LineTotals {
  line: number;
  vat: number;
  /** Total less the exact sum, so it may be below 0. */
  rounding: number;
  total: number;
}

/** The VAT on an amount in poisha; `inclusive`: the VAT that is already inside it, r / (100 + r). */
function vatOf(amount: bigint, vatPct: Num, inclusive: boolean): bigint {
  const [p, ps] = digits(vatPct);
  const hundred = 100n * 10n ** BigInt(ps);
  if (!inclusive) return times(taka(amount).toFixed(2), vatPct, 2, 2);
  const whole = hundred + p;
  return (2n * amount * p + whole) / (2n * whole);
}

/**
 * One line with its VAT (on the rounded line, always 2 decimals), and the bill it makes. `inclusive`: the price has
 * the VAT in it, so nothing is added.
 */
export function lineTotals(
  qty: Num, price: Num, vatPct: Num = 0, lineDecimals = 2, billDecimals = 2, inclusive = false,
): LineTotals {
  const line = times(qty, price, lineDecimals);
  const vat = vatOf(line, vatPct, inclusive);
  const exact = inclusive ? line : line + vat;
  const total = round(exact, 2, billDecimals) * 10n ** BigInt(2 - billDecimals);
  return { line: taka(line), vat: taka(vat), rounding: taka(total - exact), total: taka(total) };
}

/**
 * The bill discount shared over the lines by value, then each line's VAT on what is left (D44), as the API's
 * `share_discount` does; the cases are in apps/api/tests/unit/discount_vat.json. Values and discount in taka.
 */
export function vatAfterDiscount(
  lines: { value: number; vatPct: Num }[], discount: number, inclusive = false,
): { share: number; vat: number }[] {
  const values = lines.map((l) => times(1, l.value, 2));
  const total = values.reduce((a, b) => a + b, 0n);
  const off = times(1, discount, 2);
  const shares = values.map((v) => (off && total ? (2n * off * v + total) / (2n * total) : 0n));
  if (off && total) {
    let left = off - shares.reduce((a, b) => a + b, 0n);
    // What rounding leaves over goes to the largest line first (the sort keeps the order of equal ones).
    for (const i of values.map((_, n) => n).sort((a, b) => Number(values[b] - values[a]))) {
      const room = values[i] - shares[i];
      const most = left < room ? left : room;
      const step = most > -shares[i] ? most : -shares[i];
      shares[i] += step;
      left -= step;
    }
  }
  return lines.map((l, i) => ({
    share: taka(shares[i]),
    vat: taka(vatOf(values[i] - shares[i], l.vatPct, inclusive)),
  }));
}

export type ProfitType = 'none' | 'percent' | 'amount';

/** Sale price of one unit: its cost plus the shop's default profit. Null when there is nothing to suggest. */
export function suggestedPrice(cost: Num | null | undefined, type: ProfitType | undefined, profit: Num | null | undefined): number | null {
  if (!type || type === 'none' || cost === null || cost === undefined || !(Number(cost) > 0)) return null;
  const [c, cs] = digits(cost);
  const [p, ps] = digits(profit ?? 0);
  if (type === 'percent') return taka(round(c * (100n * 10n ** BigInt(ps) + p), cs + ps + 2, 2));
  return taka(round(c * 10n ** BigInt(ps) + p * 10n ** BigInt(cs), cs + ps, 2));
}
