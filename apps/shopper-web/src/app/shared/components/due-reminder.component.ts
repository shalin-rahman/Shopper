import { Component, Input, inject } from '@angular/core';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { LocaleService } from '../../core/i18n/locale.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';

/** A Bangladeshi mobile number as `8801XXXXXXXXX`, or null for anything a message cannot be sent to. */
export function mobileNumber(phone: string | null | undefined): string | null {
  const digits = (phone ?? '')
    .replace(/[০-৯]/g, (d) => String(d.charCodeAt(0) - 0x09e6))
    .replace(/[\s().-]/g, '');
  const match = /^(?:\+?88)?(01[3-9]\d{8})$/.exec(digits);
  return match ? `88${match[1]}` : null;
}

/** Opens WhatsApp or SMS with a reminder written in. The staff send it: Shopper sends and keeps nothing. */
@Component({
  selector: 'app-due-reminder',
  standalone: true,
  imports: [TranslocoModule],
  template: `
    @if (number(); as to) {
      <span class="flex flex-wrap gap-x-3 text-xs font-bold">
        <a class="inline-block py-1 text-shopper-primary underline" target="_blank" rel="noopener noreferrer"
          [href]="'https://wa.me/' + to + '?text=' + text()"
          [attr.aria-label]="'party.remind.whatsappTo' | transloco: { name }">{{ 'party.remind.whatsapp' | transloco }}</a>
        <a class="inline-block py-1 text-shopper-primary underline"
          [href]="'sms:+' + to + '?body=' + text()"
          [attr.aria-label]="'party.remind.smsTo' | transloco: { name }">{{ 'party.remind.sms' | transloco }}</a>
      </span>
    }
  `,
})
export class DueReminderComponent {
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly shop = inject(TenantSettingsStore);

  @Input() phone?: string | null;
  @Input() name = '';
  @Input() due?: string | number | null;

  /** Nothing to remind of without a due, and no one to remind without a mobile number. */
  number(): string | null {
    return Math.round(Number(this.due ?? 0) * 100) > 0 ? mobileNumber(this.phone) : null;
  }

  text(): string {
    const s = this.shop.settings();
    const shop = this.locale.activeLang() === 'bn' ? s?.legal_title_bn || s?.legal_title_en : s?.legal_title_en || s?.legal_title_bn;
    const body = this.i18n.translate('party.remind.text', {
      name: this.name, amount: this.locale.formatCurrency(Number(this.due)),
    });
    return encodeURIComponent(shop ? `${body}\n${shop}` : body);
  }
}
