import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { finalize } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { LocaleService } from '../../core/i18n/locale.service';
import { isManager } from '../../core/nav/nav-items';
import { CustomField, CustomFieldsComponent, customFields, readCustomFields } from '../../shared/components/custom-fields.component';
import { OpeningDueComponent } from '../../shared/components/opening-due.component';
import { PartyStatementComponent } from '../../shared/components/party-statement.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { TaxNumbersComponent, readTax, taxForm } from '../../shared/components/tax-numbers.component';
import { wrongContact } from '../../shared/contact';
import { ListPagerComponent, ListSearchComponent } from '../../shared/components/list-controls.component';
import { PagedList, getPage } from '../../shared/paged-list';
import { PartyRow, dayText, dueText } from '../../shared/party';

/** Papers and where the shop pays this supplier: all optional, and named as the API names them. */
const DETAILS = [
  'trade_license_no', 'bank_name', 'bank_branch', 'bank_account_name', 'bank_account_no', 'bank_routing_no',
  'wallet_type', 'wallet_no',
] as const;
type Details = Record<(typeof DETAILS)[number], string>;

const WALLETS = ['bkash', 'nagad', 'rocket'] as const;

function detailsForm(row?: any): Details {
  return Object.fromEntries(DETAILS.map((key) => [key, row?.[key] ?? ''])) as Details;
}

@Component({
  selector: 'app-suppliers-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, TaxNumbersComponent, CustomFieldsComponent, PartyStatementComponent, OpeningDueComponent, ListSearchComponent, ListPagerComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.suppliers' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'suppliers.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadSuppliers()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" (btnClick)="openCreate()">
            {{ 'suppliers.addTitle' | transloco }}
          </app-shopper-button>
        </div>
      </div>

      @if (notice(); as n) {
        <div
          class="rounded-2xl border px-4 py-3 text-sm font-semibold"
          [ngClass]="n.error ? 'border-shopper-danger/40 text-shopper-danger' : 'border-shopper-success/40 text-shopper-success'"
        >
          {{ n.text }}
        </div>
      }

      @if (showForm()) {
        <form (ngSubmit)="saveSupplier()" class="form-card form-grid md:grid-cols-3">
          <div>
            <label for="suppliers-code" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'suppliers.cols.code' | transloco }}</label>
            <input id="suppliers-code" [(ngModel)]="formCode" name="code" maxlength="32" [disabled]="!!editingId()" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text disabled:opacity-60" />
          </div>
          <div>
            <label for="suppliers-nameEn" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'suppliers.cols.nameEn' | transloco }}</label>
            <input id="suppliers-nameEn" [(ngModel)]="formNameEn" name="nameEn" maxlength="200" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="suppliers-nameBn" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'suppliers.nameBn' | transloco }}</label>
            <input id="suppliers-nameBn" [(ngModel)]="formNameBn" name="nameBn" maxlength="200" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="suppliers-phone" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'suppliers.cols.phone' | transloco }}</label>
            <input id="suppliers-phone" [(ngModel)]="formPhone" name="phone" type="tel" maxlength="40" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="suppliers-email" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'suppliers.cols.email' | transloco }}</label>
            <input id="suppliers-email" [(ngModel)]="formEmail" name="email" maxlength="254" type="email" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="suppliers-address" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'suppliers.cols.address' | transloco }}</label>
            <input id="suppliers-address" [(ngModel)]="formAddress" name="address" maxlength="500" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <app-tax-numbers [numbers]="formTax" />
          <label class="field">
            <span class="field__label">{{ 'suppliers.terms' | transloco }}</span>
            <input [(ngModel)]="formTerms" name="terms" type="number" min="0" max="3650" step="1" class="field__control field__control--figures" />
          </label>
          @for (key of details; track key) {
            <label class="field" [htmlFor]="'supplier-' + key">
              <span class="field__label">{{ 'suppliers.details.' + key | transloco }}</span>
              @if (key === 'wallet_type') {
                <select [id]="'supplier-' + key" [(ngModel)]="formDetails[key]" [name]="key" class="field__control">
                  <option value="">—</option>
                  @for (w of wallets; track w) {
                    <option [value]="w">{{ 'procurement.methods.' + w | transloco }}</option>
                  }
                </select>
              } @else {
                <input [id]="'supplier-' + key" [(ngModel)]="formDetails[key]" [name]="key" type="text" maxlength="300" autocomplete="off" class="field__control" />
              }
            </label>
          }
          <app-custom-fields [fields]="formCustom" />
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="cancelForm()">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (panel(); as open) {
        @if (open.show === 'statement') {
          <app-party-statement kind="suppliers" [party]="open.party" (closed)="panel.set(null)" />
        } @else {
          <app-opening-due kind="suppliers" [party]="open.party" (saved)="openingSaved()" (closed)="panel.set(null)" />
        }
      }

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        <app-list-search class="mb-4 block max-w-xs" [list]="list" />
        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          <app-shopper-data-grid [data]="suppliers()" [columns]="columns">
            <ng-template #cell let-row="row" let-col="col">
              @switch (col.key) {
                @case ('total_due') {
                  <span class="whitespace-nowrap font-black">{{ due(row) }}</span>
                }
                @case ('oldest_due_date') {
                  <span class="whitespace-nowrap">{{ day(row.oldest_due_date) }}</span>
                }
                @default {
                  <span [class.font-black]="col.bold" [class.text-shopper-primary]="col.bold">{{ row[col.key] }}</span>
                }
              }
            </ng-template>
            <ng-template #actions let-row="row">
              <div class="flex flex-wrap justify-end gap-2">
                <app-shopper-button variant="secondary" size="sm" (btnClick)="openPanel('statement', row)">
                  {{ 'party.statement' | transloco }}
                </app-shopper-button>
                @if (manager()) {
                  <app-shopper-button variant="outline" size="sm" (btnClick)="openPanel('opening', row)">
                    {{ 'party.setOpening' | transloco }}
                  </app-shopper-button>
                }
                <app-shopper-button variant="outline" size="sm" (btnClick)="openEdit(row)">
                  {{ 'staff.edit' | transloco }}
                </app-shopper-button>
              </div>
            </ng-template>
          </app-shopper-data-grid>
          <app-list-pager [list]="list" />
        }
      </div>
    </div>
  `
})
export class SuppliersPageComponent implements OnInit, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly locale = inject(LocaleService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/suppliers`;

  readonly list = new PagedList<any>((query) =>
    getPage<any>(this.http, this.base, query).pipe(finalize(() => this.answered.set(true))),
  );
  readonly suppliers = this.list.items;
  /** Only the first answer takes the list's place: a search keeps its box. */
  private readonly answered = signal(false);
  readonly loading = computed(() => !this.answered() && this.list.loading());
  saving = signal(false);
  showForm = signal(false);
  editingId = signal<string | null>(null);
  notice = signal<{ text: string; error: boolean } | null>(null);
  /** What is open for one supplier, above the list. */
  panel = signal<{ show: 'statement' | 'opening'; party: PartyRow } | null>(null);
  /** The API lets these roles set an opening due. */
  readonly manager = computed(() => isManager(this.auth.role()));

  formCode = '';
  formNameEn = '';
  formNameBn = '';
  formPhone = '';
  formEmail = '';
  formAddress = '';
  formTax = taxForm();
  formTerms: number | null = null;
  readonly details = DETAILS;
  readonly wallets = WALLETS;
  formDetails = detailsForm();
  formCustom: CustomField[] = [];

  columns = [
    { key: 'code', label: 'suppliers.cols.code', bold: true },
    { key: 'name_en', label: 'suppliers.cols.nameEn' },
    { key: 'total_due', label: 'party.suppliers.due', align: 'right' },
    { key: 'oldest_due_date', label: 'party.oldest' },
    { key: 'phone', label: 'suppliers.cols.phone' },
    { key: 'email', label: 'suppliers.cols.email' },
    { key: 'address', label: 'suppliers.cols.address' }
  ];

  ngOnInit() {
    this.loadSuppliers();
  }

  loadSuppliers() {
    this.list.load();
  }

  ngOnDestroy() {
    this.list.destroy();
  }

  openCreate() {
    // Add during an edit turns the open form into an empty one; only a second Add closes it.
    const wasEditing = !!this.editingId();
    this.editingId.set(null);
    this.formCode = '';
    this.formNameEn = '';
    this.formNameBn = '';
    this.formPhone = '';
    this.formEmail = '';
    this.formAddress = '';
    this.formTax = taxForm();
    this.formTerms = null;
    this.formDetails = detailsForm();
    this.formCustom = [];
    this.panel.set(null);
    this.showForm.set(wasEditing || !this.showForm());
  }

  openEdit(row: any) {
    this.editingId.set(row.id);
    this.formCode = row.code ?? '';
    this.formNameEn = row.name_en ?? '';
    this.formNameBn = row.name_bn ?? '';
    this.formPhone = row.phone ?? '';
    this.formEmail = row.email ?? '';
    this.formAddress = row.address ?? '';
    this.formTax = taxForm(row);
    this.formTerms = row.payment_terms_days ?? null;
    this.formDetails = detailsForm(row);
    this.formCustom = customFields(row.attributes);
    this.panel.set(null);
    this.showForm.set(true);
  }

  openPanel(show: 'statement' | 'opening', party: PartyRow) {
    this.cancelForm();
    this.notice.set(null);
    this.panel.set({ show, party });
  }

  openingSaved() {
    this.panel.set(null);
    this.notice.set({ text: this.i18n.translate('party.openingSaved'), error: false });
    this.loadSuppliers();
  }

  due(row: PartyRow): string {
    return dueText(row.total_due, this.i18n, this.locale);
  }

  day(value: string | null): string {
    return dayText(value, this.locale);
  }

  cancelForm() {
    this.editingId.set(null);
    this.showForm.set(false);
  }

  saveSupplier() {
    this.notice.set(null);
    const nameEn = this.formNameEn.trim();
    const code = this.formCode.trim();
    const id = this.editingId();
    if (!nameEn || (!id && !code)) {
      this.notice.set({ text: this.i18n.translate('suppliers.formRequired'), error: true });
      return;
    }
    const wrong = wrongContact(this.formPhone, this.formEmail);
    if (wrong) {
      this.notice.set({ text: this.i18n.translate(`common.wrong.${wrong}`), error: true });
      return;
    }
    const tax = readTax(this.formTax);
    if (tax.wrong) {
      this.notice.set({ text: this.i18n.translate(`tax.wrong.${tax.wrong}`), error: true });
      return;
    }
    const terms = this.formTerms;
    if (terms !== null && !(Number.isInteger(terms) && terms >= 0 && terms <= 3650)) {
      this.notice.set({ text: this.i18n.translate('suppliers.termsInvalid'), error: true });
      return;
    }
    this.saving.set(true);
    const body = {
      name_en: nameEn,
      name_bn: this.formNameBn.trim() || nameEn,
      phone: this.formPhone.trim() || null,
      email: this.formEmail.trim() || null,
      address: this.formAddress.trim() || null,
      ...Object.fromEntries(DETAILS.map((key) => [key, this.formDetails[key].trim() || null])),
      attributes: readCustomFields(this.formCustom),
      ...tax.numbers,
      payment_terms_days: terms,
    };
    const call = id
      ? this.http.patch(`${this.base}/${id}`, body)
      : this.http.post(this.base, { code, ...body });

    call.subscribe({
      next: () => {
        this.saving.set(false);
        this.cancelForm();
        this.notice.set({ text: this.i18n.translate('suppliers.saved'), error: false });
        this.loadSuppliers();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: supDetail(err) ?? this.i18n.translate('suppliers.saveFailed'), error: true });
      }
    });
  }
}

function supDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
