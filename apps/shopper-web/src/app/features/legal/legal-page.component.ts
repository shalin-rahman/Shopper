import { Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { TranslocoPipe } from '@ngneat/transloco';

import { LocaleService } from '../../core/i18n/locale.service';
import { LEGAL_DRAFT, LEGAL_INFO, LEGAL_SECTIONS, LegalDoc } from './legal-info';

@Component({
  selector: 'app-legal-page',
  standalone: true,
  imports: [RouterLink, TranslocoPipe],
  template: `
    <main class="min-h-screen bg-shopper-bg px-4 py-10">
      <article class="mx-auto max-w-2xl space-y-6 break-words rounded-3xl border border-shopper-border bg-shopper-surface p-6 text-shopper-text sm:p-8">
        <div class="flex flex-wrap items-center justify-between gap-3 text-sm font-bold">
          <a routerLink="/login" class="py-2 text-shopper-primary hover:underline">{{ 'register.backToLogin' | transloco }}</a>
          <button type="button" class="rounded-xl border border-shopper-border px-4 py-2" [attr.lang]="other().lang" (click)="switchLanguage()">
            {{ other().label }}
          </button>
        </div>

        <h1 class="text-2xl font-extrabold">{{ 'legal.' + doc + '.title' | transloco }}</h1>
        @if (draft) {
          <p role="note" class="rounded-xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">
            {{ 'legal.draft' | transloco }}
          </p>
        }

        @for (section of sections; track section) {
          <section class="space-y-2">
            <h2 class="text-lg font-bold">{{ 'legal.' + doc + '.' + section + '.title' | transloco: info }}</h2>
            <p class="whitespace-pre-line text-sm leading-relaxed">{{ 'legal.' + doc + '.' + section + '.body' | transloco: info }}</p>
          </section>
        }

        <section class="space-y-2">
          <h2 class="text-lg font-bold">{{ 'legal.contact' | transloco }}</h2>
          <address class="text-sm not-italic leading-relaxed">
            {{ info.brand }}<br />
            {{ info.name }} ({{ 'legal.owner' | transloco }})<br />
            {{ info.address }}<br />
            <a [href]="'mailto:' + info.email" class="font-bold text-shopper-primary underline">{{ info.email }}</a>
            @if (info.phone) {
              <br /><a [href]="'tel:' + info.phone" class="font-bold text-shopper-primary underline">{{ info.phone }}</a>
            }
            @if (supportHours(); as hours) {
              <br />{{ 'legal.supportHours' | transloco }}: {{ hours }}
            }
          </address>
        </section>

        <a [routerLink]="'/' + otherDoc" class="inline-block py-2 text-sm font-bold text-shopper-primary hover:underline">
          {{ 'legal.' + otherDoc + '.title' | transloco }}
        </a>
      </article>
    </main>
  `,
})
export class LegalPageComponent {
  private readonly locale = inject(LocaleService);

  readonly doc: LegalDoc = inject(ActivatedRoute).snapshot.data['doc'];
  readonly otherDoc: LegalDoc = this.doc === 'privacy' ? 'terms' : 'privacy';
  readonly sections = LEGAL_SECTIONS[this.doc];
  readonly info = LEGAL_INFO;
  readonly draft = LEGAL_DRAFT;

  constructor() {
    // The link to the other page is at the bottom.
    window.scrollTo(0, 0);
  }

  other(): { lang: 'en' | 'bn'; label: string } {
    return this.locale.activeLang() === 'bn' ? { lang: 'en', label: 'English' } : { lang: 'bn', label: 'বাংলা' };
  }

  supportHours(): string {
    return this.info.supportHours[this.locale.activeLang() === 'bn' ? 'bn' : 'en'];
  }

  switchLanguage(): void {
    this.locale.setLanguage(this.other().lang);
  }
}
