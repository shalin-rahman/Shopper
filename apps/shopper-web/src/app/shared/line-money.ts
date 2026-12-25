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

/** One line with its VAT (on the rounded line, always 2 decimals), and the bill it makes. */
export function lineTotals(qty: Num, price: Num, vatPct: Num = 0, lineDecimals = 2, billDecimals = 2): LineTotals {
  const line = times(qty, price, lineDecimals);
  const vat = times(taka(line).toFixed(2), vatPct, 2, 2);
  const exact = line + vat;
  const total = round(exact, 2, billDecimals) * 10n ** BigInt(2 - billDecimals);
  return { line: taka(line), vat: taka(vat), rounding: taka(total - exact), total: taka(total) };
}
