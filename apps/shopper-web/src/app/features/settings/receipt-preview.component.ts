import { Component, Input } from '@angular/core';

/** Fixed receipt wording, copied from apps/api/routers/receipts.py so the preview matches the print. */
export const RECEIPT_TEXT = {
  en: { bin: 'BIN:', mushak: 'Mushak 6.3 - Tax Invoice' },
  bn: { bin: 'বিআইএন:', mushak: 'মূসক ৬.৩ - কর চালান' },
} as const;

@Component({
  selector: 'app-receipt-preview',
  standalone: true,
  template: `
    <div class="receipt" [attr.lang]="lang">
      <p class="receipt__title">{{ title || '········' }}</p>
      @for (line of lines; track $index) {
        <p>{{ line }}</p>
      }
      @if (bin.trim()) {
        <p>{{ text[lang].bin }} {{ bin.trim() }}</p>
      }
      @if (mushak) {
        <p>{{ text[lang].mushak }}</p>
      }
      <p class="receipt__rule" aria-hidden="true"></p>
      <span class="receipt__ghost" aria-hidden="true"></span>
      <span class="receipt__ghost receipt__ghost--short" aria-hidden="true"></span>
    </div>
  `,
  styleUrl: './receipt-preview.component.scss',
})
export class ReceiptPreviewComponent {
  @Input() title = '';
  @Input() bin = '';
  @Input() lines: string[] = [];
  @Input() lang: 'en' | 'bn' = 'en';
  @Input() mushak = false;
  readonly text = RECEIPT_TEXT;
}
