import { Component, Input } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';

export const TAX_KINDS = ['bin', 'nid', 'tin'] as const;
export type TaxKind = (typeof TAX_KINDS)[number];
export type TaxNumbers = Record<TaxKind, string>;

const LENGTHS: Record<TaxKind, number[]> = { bin: [13], nid: [10, 13, 17], tin: [12] };

/** What the form shows for a stored customer, supplier or none. */
export function taxForm(row?: Partial<Record<TaxKind, string | null>> | null): TaxNumbers {
  return { bin: row?.bin ?? '', nid: row?.nid ?? '', tin: row?.tin ?? '' };
}

/** Plain digits: Bangla digits become English ones; spaces and hyphens go. Same rule as the API. */
function digits(text: string): string {
  return text.replace(/[\s-]/g, '').replace(/[০-৯]/g, (d) => String(d.charCodeAt(0) - 0x09e6));
}

/** The numbers as the API takes them, null for an empty one, or the first kind that is wrong. */
export function readTax(form: TaxNumbers): { numbers: Record<TaxKind, string | null>; wrong: TaxKind | null } {
  const numbers = { bin: null, nid: null, tin: null } as Record<TaxKind, string | null>;
  let wrong: TaxKind | null = null;
  for (const kind of TAX_KINDS) {
    const text = digits(form[kind]);
    if (text && !(/^[0-9]+$/.test(text) && LENGTHS[kind].includes(text.length))) wrong ??= kind;
    numbers[kind] = text || null;
  }
  return { numbers, wrong };
}

/** Three fields for a grid form. The parent keeps the object and reads it with readTax. */
@Component({
  selector: 'app-tax-numbers',
  standalone: true,
  imports: [FormsModule, TranslocoModule],
  styles: [':host { display: contents; }'],
  template: `
    @for (kind of kinds; track kind) {
      <label class="field">
        <span class="field__label">{{ 'tax.' + kind | transloco }}</span>
        <input [(ngModel)]="numbers[kind]" [ngModelOptions]="{ standalone: true }" [attr.name]="kind" type="text"
          inputmode="numeric" maxlength="24" autocomplete="off" class="field__control field__control--figures" />
        <span class="text-xs text-shopper-muted">{{ 'tax.hint.' + kind | transloco }}</span>
      </label>
    }
  `,
})
export class TaxNumbersComponent {
  @Input({ required: true }) numbers!: TaxNumbers;
  readonly kinds = TAX_KINDS;
}
