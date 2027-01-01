import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { LegalLinksComponent } from '../../shared/components/legal-links.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { LEGAL_INFO } from '../legal/legal-info';
import { isWeakPassword } from '../../core/auth/weak-password';

@Component({
  selector: 'app-register-page',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslocoPipe, LegalLinksComponent, ShopperButtonComponent],
  template: `
    <div class="flex min-h-screen items-center justify-center bg-shopper-bg px-4 py-10">
      @if (!createdSubdomain()) {
      <form
        class="w-full max-w-md form-card form-grid shadow-2xl"
        (ngSubmit)="submit()"
      >
        <div>
          <h1 class="text-2xl font-extrabold tracking-tight text-shopper-text">{{ 'register.title' | transloco }}</h1>
          <p class="mt-1 text-sm text-shopper-muted">{{ 'register.subtitle' | transloco }}</p>
        </div>

        <div class="space-y-1">
          <label for="reg-subdomain" class="text-xs font-bold uppercase tracking-widest text-shopper-muted">
            {{ 'register.subdomain' | transloco }}
          </label>
          <input
            id="reg-subdomain"
            name="subdomain"
            required
            maxlength="63"
            autocapitalize="none"
            spellcheck="false"
            [(ngModel)]="subdomain"
            placeholder="my-shop"
            class="field__control"
          />
        </div>

        <div class="space-y-1">
          <label for="reg-en" class="text-xs font-bold uppercase tracking-widest text-shopper-muted">
            {{ 'register.companyEn' | transloco }}
          </label>
          <input id="reg-en" name="companyEn" required maxlength="200" [(ngModel)]="companyNameEn" class="field__control" />
        </div>

        <div class="space-y-1">
          <label for="reg-bn" class="text-xs font-bold uppercase tracking-widest text-shopper-muted">
            {{ 'register.companyBn' | transloco }}
          </label>
          <input id="reg-bn" name="companyBn" lang="bn" required maxlength="200" [(ngModel)]="companyNameBn" class="field__control" />
        </div>

        <div class="space-y-1">
          <label for="reg-user" class="text-xs font-bold uppercase tracking-widest text-shopper-muted">
            {{ 'register.adminUser' | transloco }}
          </label>
          <input id="reg-user" name="adminUser" required maxlength="50" autocomplete="username" [(ngModel)]="adminUsername" class="field__control" />
        </div>

        <div class="space-y-1">
          <label for="reg-pass" class="text-xs font-bold uppercase tracking-widest text-shopper-muted">
            {{ 'register.adminPass' | transloco }}
          </label>
          <input
            id="reg-pass"
            name="adminPass"
            type="password"
            minlength="8"
            maxlength="128"
            autocomplete="new-password"
            required
            [(ngModel)]="adminPassword"
            class="field__control"
          />
        </div>

        <label class="flex items-start gap-3 text-sm text-shopper-text">
          <input type="checkbox" name="agreed" class="mt-1 h-4 w-4 shrink-0" [(ngModel)]="agreed" />
          <span>{{ 'register.agree' | transloco }}</span>
        </label>
        <app-legal-links />

        @if (error()) {
          <p role="alert" class="text-sm font-semibold text-shopper-danger">{{ error() }}</p>
        }
        @if (createdSubdomain()) {
          <p role="status" class="text-sm font-semibold text-shopper-success">
            {{ (pending() ? 'register.pending' : 'register.created') | transloco: { subdomain: createdSubdomain() } }}
          </p>
        }

        <app-shopper-button class="w-full" type="submit" [loading]="busy()">
          {{ 'register.submit' | transloco }}
        </app-shopper-button>

        <div class="flex items-center justify-between pt-2 text-xs font-bold">
          <a routerLink="/login" class="text-shopper-primary hover:underline">{{ 'register.backToLogin' | transloco }}</a>
          <a routerLink="/marketplace" class="text-shopper-muted hover:text-shopper-text">{{ 'marketplace.link' | transloco }}</a>
        </div>
      </form>
      }
    </div>
  `,
})
export class RegisterPageComponent {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  private readonly i18n = inject(TranslocoService);

  subdomain = '';
  companyNameEn = '';
  companyNameBn = '';
  adminUsername = 'admin';
  adminPassword = '';
  agreed = false;

  readonly busy = signal(false);
  readonly error = signal<string | null>(null);
  readonly createdSubdomain = signal<string | null>(null);
  readonly pending = signal(false);

  submit(): void {
    if (this.createdSubdomain()) return;
    const sub = this.subdomain.trim().toLowerCase();
    if (!sub || !this.companyNameEn.trim() || !this.companyNameBn.trim() || this.adminUsername.trim().length < 3 || this.adminPassword.length < 8) {
      this.error.set(this.i18n.translate('register.validation'));
      return;
    }
    if (!/^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/.test(sub)) {
      this.error.set(this.i18n.translate('register.subdomainInvalid'));
      return;
    }

    if (!this.agreed) {
      this.error.set(this.i18n.translate('register.mustAgree'));
      return;
    }

    this.busy.set(true);
    this.error.set(null);
    this.http
      .post<{ subdomain: string; status?: string }>(`${environment.apiBaseUrl}/v1/register`, {
        subdomain: sub,
        company_name_en: this.companyNameEn.trim(),
        company_name_bn: this.companyNameBn.trim(),
        admin_username: this.adminUsername.trim(),
        admin_password: this.adminPassword,
        terms_version: LEGAL_INFO.version,
      })
      .subscribe({
        next: (res) => {
          this.busy.set(false);
          this.pending.set(res.status === 'pending');
          this.createdSubdomain.set(res.subdomain || sub);
          // A shop that waits for approval cannot sign in yet, so its message stays.
          if (!this.pending()) {
            setTimeout(() => void this.router.navigate(['/login']), 1200);
          }
        },
        error: (err: unknown) => {
          this.busy.set(false);
          const res = err instanceof HttpErrorResponse ? err : null;
          const detail = res?.error?.detail;
          const key =
            res?.status === 429
              ? 'register.tooMany'
              : detail === 'This name is reserved'
                ? 'register.reservedName'
                : isWeakPassword(err)
                  ? 'password.weak'
                  : null;
          if (key) {
            this.error.set(this.i18n.translate(key));
            return;
          }
          this.error.set(typeof detail === 'string' ? detail : this.i18n.translate('register.failed'));
        },
      });
  }
}
