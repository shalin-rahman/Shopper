import { HttpClient } from '@angular/common/http';
import { Component, EventEmitter, Output, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { isWeakPassword } from '../../core/auth/weak-password';
import { apiError } from '../../features/invoices/invoice.service';

/** A signed-in user changes their own password. The API ends every other session. */
@Component({
  selector: 'app-password-change',
  standalone: true,
  imports: [FormsModule, TranslocoModule],
  template: `
    <div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 text-left">
      <form class="password-form w-full max-w-sm space-y-3 rounded-3xl border border-shopper-border bg-shopper-bg p-6 text-shopper-text" (ngSubmit)="submit()">
        <h3 class="text-lg font-black">{{ 'password.title' | transloco }}</h3>
        <label class="block text-xs font-bold text-shopper-muted">{{ 'password.current' | transloco }}
          <input class="field__control mt-1" type="password" name="current" autocomplete="current-password" [(ngModel)]="current" />
        </label>
        <label class="block text-xs font-bold text-shopper-muted">{{ 'password.new' | transloco }}
          <input class="field__control mt-1" type="password" name="next" autocomplete="new-password" [(ngModel)]="next" />
        </label>
        @if (message()) {
          <p class="text-sm font-semibold" role="alert">{{ message() }}</p>
        }
        <div class="flex justify-end gap-4 text-sm font-bold">
          <button type="button" (click)="closed.emit()">{{ 'entry.back' | transloco }}</button>
          <button type="submit" class="text-shopper-primary" [disabled]="saving() || done()">{{ 'entry.confirm' | transloco }}</button>
        </div>
      </form>
    </div>
  `,
})
export class PasswordChangeComponent {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  @Output() closed = new EventEmitter<void>();
  readonly saving = signal(false);
  readonly done = signal(false);
  readonly message = signal('');
  current = '';
  next = '';

  submit(): void {
    if (this.next.length < 8) {
      this.message.set(this.i18n.translate('password.short'));
      return;
    }
    this.saving.set(true);
    const body = { current_password: this.current, new_password: this.next };
    this.http.post<{ access_token: string }>(`${environment.apiBaseUrl}/v1/tenant/auth/password`, body).subscribe({
      next: (res) => {
        this.auth.useToken(res.access_token);
        this.saving.set(false);
        this.done.set(true);
        this.message.set(this.i18n.translate('password.done'));
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.message.set(isWeakPassword(err) ? this.i18n.translate('password.weak') : (apiError(err) ?? this.i18n.translate('entry.failed')));
      },
    });
  }
}
