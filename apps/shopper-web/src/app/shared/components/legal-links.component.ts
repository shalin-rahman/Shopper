import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TranslocoPipe } from '@ngneat/transloco';

/** Links to the privacy and terms pages, for the pages people see before they sign in. */
@Component({
  selector: 'app-legal-links',
  standalone: true,
  imports: [RouterLink, TranslocoPipe],
  template: `
    <nav class="flex flex-wrap justify-center gap-x-6 text-xs font-bold text-shopper-muted" [attr.aria-label]="'legal.links' | transloco">
      <a routerLink="/privacy" class="py-2 hover:text-shopper-text">{{ 'legal.privacy.title' | transloco }}</a>
      <a routerLink="/terms" class="py-2 hover:text-shopper-text">{{ 'legal.terms.title' | transloco }}</a>
    </nav>
  `,
})
export class LegalLinksComponent {}
