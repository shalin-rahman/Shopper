import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { saveBlob } from '../reports/save-blob';

/** The admin takes a copy of everything the shop owns. */
@Component({
  selector: 'app-data-download',
  standalone: true,
  imports: [ShopperButtonComponent, TranslocoPipe],
  template: `
    <section class="space-y-3" aria-labelledby="settings-export">
      <h3 id="settings-export" class="section-title">{{ 'settings.export.title' | transloco }}</h3>
      <p class="muted max-w-prose text-sm">{{ 'settings.export.hint' | transloco }}</p>
      @if (error(); as key) {
        <p class="notice notice--error" role="alert">{{ key | transloco }}</p>
      }
      <app-shopper-button type="button" [loading]="loading()" (btnClick)="download()">{{ 'settings.export.button' | transloco }}</app-shopper-button>
    </section>
  `,
})
export class DataDownloadComponent {
  private readonly http = inject(HttpClient);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  download(): void {
    if (this.loading()) return;
    this.loading.set(true);
    this.error.set(null);
    this.http.get(`${environment.apiBaseUrl}/v1/tenant/settings/data-export`, { responseType: 'blob', observe: 'response' }).subscribe({
      next: (res) => {
        this.loading.set(false);
        const name = /filename="([^"]+)"/.exec(res.headers.get('Content-Disposition') ?? '')?.[1];
        saveBlob(res.body!, name ?? 'shop-data.zip');
      },
      error: (e: HttpErrorResponse) => {
        this.loading.set(false);
        this.error.set(e.status === 409 ? 'settings.export.busy' : 'settings.export.failed');
      },
    });
  }
}
