import { Component, ElementRef, ViewChild, OnDestroy, OnInit, computed, inject, signal, viewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { Subscription, finalize, map } from 'rxjs';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { EntryActionsComponent, EntryField } from '../../shared/components/entry-actions.component';
import { LocaleService } from '../../core/i18n/locale.service';
import { isManager } from '../../core/nav/nav-items';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { CustomField, CustomFieldsComponent, customFields, readCustomFields } from '../../shared/components/custom-fields.component';
import { OpeningDueComponent } from '../../shared/components/opening-due.component';
import { DueReminderComponent } from '../../shared/components/due-reminder.component';
import { PartyStatementComponent } from '../../shared/components/party-statement.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { TaxNumbersComponent, readTax, taxForm } from '../../shared/components/tax-numbers.component';
import { wrongContact } from '../../shared/contact';
import { PartyRow, dayText, dueText } from '../../shared/party';
import {
  INVOICE_PAGE_MAX, InvoiceRow, InvoiceService, PAY_METHODS, PayMethod, apiError, moneyText, RequestKey, lostResponse,
} from '../invoices/invoice.service';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';
import { ListPagerComponent, ListSearchComponent } from '../../shared/components/list-controls.component';
import { PickerComponent } from '../../shared/components/picker.component';
import { PagedList, getPage } from '../../shared/paged-list';

/** A label and a list filter only: it changes no price. */
const CUSTOMER_TYPES = ['retail', 'wholesale'] as const;
type CustomerType = (typeof CUSTOMER_TYPES)[number];

/** Whose limit counts for a customer: the shop's, none, their own, or no credit at all. */
type CreditChoice = 'default' | 'unlimited' | 'own' | 'none';

function creditChoice(row: any): CreditChoice {
  if (row?.credit_allowed === false) return 'none';
  if (row?.credit_unlimited) return 'unlimited';
  return row?.credit_limit == null ? 'default' : 'own';
}

@Component({
  selector: 'app-customers-page',
  standalone: true,
  imports: [CommonModule, DueReminderComponent, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, TaxNumbersComponent, CustomFieldsComponent, PartyStatementComponent, OpeningDueComponent, BankAccountPickerComponent, EntryActionsComponent, PickerComponent, ListSearchComponent, ListPagerComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.customers' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'customers.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadAll()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="secondary" [disabled]="saving()" (btnClick)="collectionForm() ? closeCollection() : openCollection()">
            {{ 'customers.recordCollection' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" (btnClick)="openCreate()">
            {{ 'customers.addTitle' | transloco }}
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

      @if (showAddForm()) {
        <form (ngSubmit)="saveCustomer()" class="form-card form-grid md:grid-cols-3">
          <div>
            <label for="customers-nameEn" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.cols.nameEn' | transloco }}</label>
            <input #firstField id="customers-nameEn" [(ngModel)]="formNameEn" name="nameEn" maxlength="200" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="customers-phone" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.phone' | transloco }}</label>
            <input id="customers-phone" [(ngModel)]="formPhone" name="phone" type="tel" maxlength="40" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="customers-code" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.code' | transloco }}</label>
            <input id="customers-code" [(ngModel)]="formCode" name="code" maxlength="32" [placeholder]="editingId() ? '' : ('invoices.counter.numberAuto' | transloco)" [disabled]="!!editingId()" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text disabled:opacity-60" />
          </div>
          <div>
            <label for="customers-nameBn" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.nameBn' | transloco }}</label>
            <input id="customers-nameBn" [(ngModel)]="formNameBn" name="nameBn" maxlength="200" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="customers-email" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.email' | transloco }}</label>
            <input id="customers-email" [(ngModel)]="formEmail" name="email" maxlength="254" type="email" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="customers-address" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.address' | transloco }}</label>
            <input id="customers-address" [(ngModel)]="formAddress" name="address" maxlength="500" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <label class="field">
            <span class="field__label">{{ 'customers.deliveryAddress' | transloco }}</span>
            <input [(ngModel)]="formDelivery" name="deliveryAddress" maxlength="300" type="text" class="field__control" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'customers.type' | transloco }}</span>
            <select [(ngModel)]="formType" name="customerType" class="field__control">
              @for (t of types; track t) {
                <option [value]="t">{{ 'customers.types.' + t | transloco }}</option>
              }
            </select>
          </label>
          <app-tax-numbers [numbers]="formTax" />
          @if (manager()) {
            <label class="field">
              <span class="field__label">{{ 'customers.credit.label' | transloco }}</span>
              <select [(ngModel)]="formCredit" name="credit" class="field__control">
                <option value="default">{{ 'customers.credit.useDefault' | transloco: { limit: shopLimit() } }}</option>
                <option value="unlimited">{{ 'customers.credit.unlimited' | transloco }}</option>
                <option value="own">{{ 'customers.credit.own' | transloco }}</option>
                <option value="none">{{ 'customers.credit.none' | transloco }}</option>
              </select>
            </label>
            @if (formCredit === 'own') {
              <label class="field">
                <span class="field__label">{{ 'customers.credit.amount' | transloco }}</span>
                <input [(ngModel)]="formLimit" name="creditLimit" type="number" min="0" step="0.01" class="field__control field__control--figures" />
              </label>
            }
          } @else {
            <p class="field md:col-span-3">
              <span class="field__label">{{ 'customers.credit.label' | transloco }}</span>
              <span class="text-sm text-shopper-text">{{ creditText(formRow) }} · {{ 'customers.credit.managerOnly' | transloco }}</span>
            </p>
          }
          <app-custom-fields [fields]="formCustom" />
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="cancelCustomerForm()">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'customers.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (collectionForm(); as form) {
        <form #collectionBox (ngSubmit)="submitCollection()" class="form-card form-grid md:grid-cols-2">
          <app-picker [heading]="'invoices.cols.customer' | transloco" [find]="findCustomers" [show]="customerLabel"
                      [value]="colCustomer()" [disabled]="!!form.applying" (picked)="chooseCustomer($event)" />
          <label class="field">
            <span class="field__label">{{ 'customers.invoiceSearch' | transloco }}</span>
            <input [(ngModel)]="colSearch" (ngModelChange)="onSearch()" name="colSearch" type="search" maxlength="128" autocomplete="off" class="field__control" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'customers.collectionInvoice' | transloco }}</span>
            <select [(ngModel)]="colInvoiceId" (ngModelChange)="onInvoice()" [disabled]="!colCustomerId" name="colInvoiceId" class="field__control">
              <option value="">—</option>
              @if (ownInvoices().length) {
                <optgroup [label]="'customers.ownInvoices' | transloco">
                  @for (i of ownInvoices(); track i.id) {
                    <option [value]="i.id">{{ describe(i) }}</option>
                  }
                </optgroup>
              }
              @if (tillSales().length) {
                <optgroup [label]="'customers.tillSales' | transloco">
                  @for (i of tillSales(); track i.id) {
                    <option [value]="i.id">{{ describe(i) }}</option>
                  }
                </optgroup>
              }
            </select>
            @if (chosenTillSale()) {
              <span class="text-xs text-shopper-muted">{{ 'customers.tillLinkHint' | transloco }}</span>
            }
            @if (colCustomerId && invoicesLoaded() && !ownInvoices().length && !tillSales().length) {
              <span class="text-xs text-shopper-muted">{{ 'customers.noUnpaid' | transloco }}</span>
            }
            @if (ownInvoices().length >= pageMax || tillSales().length >= pageMax) {
              <span class="text-xs text-shopper-muted">{{ 'customers.newestOnly' | transloco: { count: pageMax } }}</span>
            }
          </label>
          <label class="field">
            <span class="field__label">{{ 'invoices.moneyAmount' | transloco }}</span>
            <input [(ngModel)]="colAmount" name="colAmount" type="number" min="0.01" step="0.01" class="field__control field__control--figures" />
          </label>
          @if (!form.applying) {
            <label class="field">
              <span class="field__label">{{ 'invoices.method' | transloco }}</span>
              <select [(ngModel)]="colMethod" name="colMethod" class="field__control">
                @for (m of methods; track m) {
                  <option [value]="m">{{ 'invoices.methods.' + m | transloco }}</option>
                }
              </select>
            </label>
            @if (isBank(colMethod)) {
            <app-bank-account-picker [(accountId)]="bankAccount" />
            }
            <label class="field">
              <span class="field__label">{{ 'invoices.reference' | transloco }}</span>
              <input [(ngModel)]="colRef" name="colRef" type="text" class="field__control" />
            </label>
          }
          <div class="form-actions">
            <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="closeCollection()">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()" [disabled]="!colInvoiceId">
              {{ (form.applying ? 'customers.applyToInvoice' : 'customers.save') | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (panel(); as open) {
        @if (open.show === 'statement') {
          <app-party-statement kind="customers" [party]="open.party" (closed)="panel.set(null)" />
        } @else {
          <app-opening-due kind="customers" [party]="open.party" (saved)="openingSaved()" (closed)="panel.set(null)" />
        }
      }

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        <div class="mb-4 flex flex-wrap items-end gap-3">
          <app-list-search class="w-full max-w-xs" [list]="list" />
          <label class="field max-w-xs">
            <span class="field__label">{{ 'customers.type' | transloco }}</span>
            <select [ngModel]="typeFilter()" (ngModelChange)="filterType($event)" class="field__control">
              <option value="">{{ 'customers.types.all' | transloco }}</option>
              @for (t of types; track t) {
                <option [value]="t">{{ 'customers.types.' + t | transloco }}</option>
              }
            </select>
          </label>
        </div>
        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          <app-shopper-data-grid
            [data]="customers()"
            [columns]="columns"
          >
            <ng-template #cell let-row="row" let-col="col">
              @switch (col.key) {
                @case ('total_due') {
                  <span class="whitespace-nowrap font-black">{{ due(row) }}</span>
                  <app-due-reminder [phone]="row.phone" [name]="label(row)" [due]="row.total_due" />
                }
                @case ('oldest_due_date') {
                  <span class="whitespace-nowrap">{{ day(row.oldest_due_date) }}</span>
                }
                @case ('customer_type') {
                  <span class="whitespace-nowrap">{{ 'customers.types.' + (row.customer_type ?? 'retail') | transloco }}</span>
                }
                @case ('credit') {
                  <span class="whitespace-nowrap">{{ creditText(row) }}</span>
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

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        <h3 class="text-lg font-bold mb-6 flex items-center gap-2">
          <span class="h-2 w-2 rounded-full bg-shopper-primary"></span>
          {{ 'customers.collectionsHistory' | transloco }}
        </h3>
        <app-list-search class="mb-4 block max-w-xs" [list]="paid" />
        <app-shopper-data-grid [data]="collections()" [columns]="collectionColumns" [loading]="paid.loading()">
          <ng-template #cell let-row="row" let-col="col">
            @switch (col.key) {
              @case ('amount') {
                <span class="whitespace-nowrap">৳ {{ row.amount | number:'1.2-2' }}</span>
              }
              @case ('payment_method') {
                <span class="whitespace-nowrap">{{ 'invoices.methods.' + row.payment_method | transloco }}</span>
              }
              @case ('created_at') {
                <span class="whitespace-nowrap">{{ row.created_at | date:'mediumDate' }}</span>
              }
              @default {
                <span [class.font-black]="col.bold">{{ row[col.key] }}</span>
              }
            }
          </ng-template>
          <ng-template #actions let-row="row">
            <app-entry-actions [row]="row" [url]="base + '/collections/' + row.id" [fields]="collectionFields" (changed)="collectionChanged()" />
            @if (hasRest(row)) {
              <div class="flex flex-wrap items-center justify-end gap-2">
                <span class="text-xs font-semibold text-shopper-danger">
                  {{ 'customers.notApplied' | transloco: { amount: taka(row.unapplied_amount) } }}
                </span>
                @if (canApply()) {
                  <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="openCollection(row)">
                    {{ 'customers.applyToInvoice' | transloco }}
                  </app-shopper-button>
                }
              </div>
            }
          </ng-template>
        </app-shopper-data-grid>
        <app-list-pager [list]="paid" />
      </div>
    </div>
  `
})
export class CustomersPageComponent implements OnInit, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly route = inject(ActivatedRoute, { optional: true });
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly locale = inject(LocaleService);
  private readonly shop = inject(TenantSettingsStore);
  private readonly invoiceApi = inject(InvoiceService);
  readonly base = `${environment.apiBaseUrl}/v1/tenant/customers`;

  readonly list = new PagedList<any>(
    (query) => getPage<any>(this.http, this.base, { ...query, customer_type: this.typeFilter() })
      .pipe(finalize(() => this.answered.set(true))),
  );
  readonly paid = new PagedList<any>((query) =>
    getPage<any>(this.http, `${this.base}/collections`, query).pipe(map((page) => ({
      total: page.total,
      items: page.items.map((r) => ({ ...r, customer_name: r.customer_en || r.customer_code || r.customer_id })),
    }))),
  );
  readonly customers = this.list.items;
  readonly collections = this.paid.items;
  readonly types = CUSTOMER_TYPES;
  typeFilter = signal<CustomerType | ''>('');
  /** Only the first answer takes the list's place: a search keeps its box. */
  private readonly answered = signal(false);
  readonly loading = computed(() => !this.answered() && this.list.loading());
  /** Whom the collection form is for. */
  readonly colCustomer = signal<any>(null);
  readonly findCustomers = (q: string) => getPage<any>(this.http, this.base, { q, limit: 20 }).pipe(map((page) => page.items));
  readonly customerLabel = (c: any) => `${c.code} · ${c.name_en}`;
  saving = signal(false);
  showAddForm = signal(false);
  /** Open when set; `applying` is the old collection being tied to an invoice, if any. */
  collectionForm = signal<{ applying: any | null } | null>(null);
  ownInvoices = signal<InvoiceRow[]>([]);
  tillSales = signal<InvoiceRow[]>([]);
  invoicesLoaded = signal(false);
  editingId = signal<string | null>(null);
  notice = signal<{ text: string; error: boolean } | null>(null);
  /** What is open for one customer, above the list. */
  panel = signal<{ show: 'statement' | 'opening'; party: PartyRow } | null>(null);
  /** The API lets these roles set credit terms and an opening due. */
  readonly manager = computed(() => isManager(this.auth.role()));

  formCode = '';
  formNameEn = '';
  formNameBn = '';
  formPhone = '';
  formEmail = '';
  formAddress = '';
  formDelivery = '';
  formType: CustomerType = 'retail';
  formCustom: CustomField[] = [];
  formTax = taxForm();
  /** The customer being edited, as listed, or null for a new one. */
  formRow: any = null;
  formCredit: CreditChoice = 'default';
  formLimit: number | null = null;

  colCustomerId = '';
  colSearch = '';
  colInvoiceId = '';
  colAmount: number | null = null;
  colMethod: PayMethod = 'cash';
  bankAccount: string | null = null;
  readonly isBank = isBankMethod;
  colRef = '';
  private readonly colRequest = new RequestKey();
  /** What the lists were last asked for. Empty means the newest. */
  private searched = '';
  private searchTimer?: ReturnType<typeof setTimeout>;
  private ownLoad?: Subscription;
  private tillLoad?: Subscription;
  private readonly collectionBox = viewChild<ElementRef<HTMLElement>>('collectionBox');

  readonly methods = PAY_METHODS;
  readonly pageMax = INVOICE_PAGE_MAX;
  /** The API lets these roles apply an old collection. */
  readonly canApply = computed(() => ['accountant', 'manager', 'admin'].includes(this.auth.role() ?? ''));

  columns = [
    { key: 'code', label: 'customers.cols.code', bold: true },
    { key: 'name_en', label: 'customers.cols.nameEn' },
    { key: 'customer_type', label: 'customers.type' },
    { key: 'total_due', label: 'party.customers.due', align: 'right' },
    { key: 'oldest_due_date', label: 'party.oldest' },
    { key: 'credit', label: 'customers.credit.label' },
    { key: 'phone', label: 'customers.cols.phone' },
    { key: 'email', label: 'customers.cols.email' },
    { key: 'billing_address_en', label: 'customers.cols.address' }
  ];

  collectionColumns = [
    { key: 'customer_name', label: 'invoices.cols.customer', bold: true },
    { key: 'amount', label: 'payments.amount', type: 'currency', align: 'right' },
    { key: 'payment_method', label: 'procurement.cols.method' },
    { key: 'reference_no', label: 'procurement.cols.reference' },
    { key: 'created_at', label: 'invoices.cols.date', type: 'date' }
  ];

  readonly collectionFields: EntryField[] = [
    { key: 'amount', label: 'payments.amount', type: 'number' },
    {
      key: 'payment_method',
      label: 'procurement.cols.method',
      type: 'select',
      options: ['cash', 'bkash', 'nagad', 'rocket', 'bank', 'card'].map((m) => ({ value: m, label: `invoices.methods.${m}` }))
    },
    { key: 'reference_no', label: 'procurement.cols.reference', type: 'text' },
    { key: 'notes', label: 'entry.notes', type: 'text' }
  ];

  collectionChanged() {
    this.list.load();
    this.paid.load();
  }

  ngOnInit() {
    // The dues report links here with the customer to find.
    this.list.q = this.route?.snapshot.queryParamMap.get('q') ?? '';
    this.loadAll();
  }

  ngOnDestroy() {
    this.stopLoading();
    this.list.destroy();
    this.paid.destroy();
  }

  loadAll() {
    this.list.load();
    this.paid.load();
  }

  filterType(type: CustomerType | '') {
    this.typeFilter.set(type);
    this.list.load(0);
  }

  chooseCustomer(customer: any) {
    this.colCustomer.set(customer);
    this.colCustomerId = customer?.id ?? '';
    this.onCustomer();
  }

  /** The add form opens ready to type. */
  @ViewChild('firstField') set firstField(input: ElementRef<HTMLInputElement> | undefined) {
    input?.nativeElement.focus();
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
    this.formDelivery = '';
    this.formType = 'retail';
    this.formCustom = [];
    this.formTax = taxForm();
    this.fillCredit(null);
    this.panel.set(null);
    this.closeCollection();
    this.showAddForm.set(wasEditing || !this.showAddForm());
  }

  openEdit(row: any) {
    this.editingId.set(row.id);
    this.formCode = row.code ?? '';
    this.formNameEn = row.name_en ?? '';
    this.formNameBn = row.name_bn ?? '';
    this.formPhone = row.phone ?? '';
    this.formEmail = row.email ?? '';
    this.formAddress = row.billing_address_en ?? '';
    this.formDelivery = row.delivery_address ?? '';
    this.formType = row.customer_type ?? 'retail';
    this.formCustom = customFields(row.attributes);
    this.formTax = taxForm(row);
    this.fillCredit(row);
    this.panel.set(null);
    this.closeCollection();
    this.showAddForm.set(true);
  }

  openPanel(show: 'statement' | 'opening', party: PartyRow) {
    this.cancelCustomerForm();
    this.closeCollection();
    this.notice.set(null);
    this.panel.set({ show, party });
  }

  openingSaved() {
    this.panel.set(null);
    this.notice.set({ text: this.i18n.translate('party.openingSaved'), error: false });
    this.loadAll();
  }

  label(row: PartyRow): string {
    return (this.locale.activeLang() === 'bn' && row.name_bn) || row.name_en;
  }

  due(row: PartyRow): string {
    return dueText(row.total_due, this.i18n, this.locale);
  }

  day(value: string | null): string {
    return dayText(value, this.locale);
  }

  /** The shop's default as the form names it, so it is never mistaken for a customer's own "no limit". */
  shopLimit(): string {
    const limit = this.shop.settings()?.default_credit_limit;
    return limit == null ? this.i18n.translate('customers.credit.unlimited') : this.taka(limit);
  }

  creditText(row: any): string {
    const choice = creditChoice(row);
    if (choice === 'own') return this.taka(row.credit_limit);
    return this.i18n.translate(`customers.credit.${choice === 'default' ? 'useDefault' : choice}`, { limit: this.shopLimit() });
  }

  private fillCredit(row: any) {
    this.formRow = row;
    this.formCredit = creditChoice(row);
    this.formLimit = row?.credit_limit == null ? null : Number(row.credit_limit);
  }

  /** Nothing for the roles that may not set them: the API refuses the whole form otherwise. */
  private creditTerms(): object {
    if (!this.manager()) return {};
    return {
      credit_allowed: this.formCredit !== 'none',
      credit_unlimited: this.formCredit === 'unlimited',
      credit_limit: this.formCredit === 'own' ? this.formLimit!.toFixed(2) : null,
    };
  }

  cancelCustomerForm() {
    this.editingId.set(null);
    this.showAddForm.set(false);
  }

  saveCustomer() {
    this.notice.set(null);
    const nameEn = this.formNameEn.trim();
    const code = this.formCode.trim();
    const id = this.editingId();
    if (!nameEn) {
      this.notice.set({ text: this.i18n.translate('customers.formRequired'), error: true });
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
    if (this.manager() && this.formCredit === 'own' && (this.formLimit === null || !(this.formLimit >= 0))) {
      this.notice.set({ text: this.i18n.translate('customers.credit.amountRequired'), error: true });
      return;
    }
    this.saving.set(true);
    const body = {
      name_en: nameEn,
      name_bn: this.formNameBn.trim() || nameEn,
      phone: this.formPhone.trim() || null,
      email: this.formEmail.trim() || null,
      billing_address_en: this.formAddress.trim() || null,
      delivery_address: this.formDelivery.trim() || null,
      customer_type: this.formType,
      attributes: readCustomFields(this.formCustom),
      ...tax.numbers,
      ...this.creditTerms(),
    };
    const call = id
      ? this.http.patch(`${this.base}/${id}`, body)
      : this.http.post(this.base, { ...(code ? { code } : {}), ...body });

    call.subscribe({
      next: () => {
        this.saving.set(false);
        this.cancelCustomerForm();
        this.notice.set({ text: this.i18n.translate('customers.saved'), error: false });
        this.loadAll();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: apiError(err) ?? this.i18n.translate('customers.saveFailed'), error: true });
      }
    });
  }

  /** Opens the form for a new collection, or to tie an old one to an invoice. */
  openCollection(applying: any | null = null) {
    if (this.saving()) return;
    this.notice.set(null);
    this.showAddForm.set(false);
    this.panel.set(null);
    this.colRequest.reset();
    this.colCustomerId = applying?.customer_id ?? '';
    this.colCustomer.set(applying
      ? { id: applying.customer_id, code: applying.customer_code ?? '', name_en: applying.customer_en ?? applying.customer_name }
      : null);
    this.colMethod = 'cash';
    this.bankAccount = null;
    this.colRef = '';
    this.collectionForm.set({ applying });
    this.stopLoading();
    this.colSearch = '';
    this.searched = '';
    this.tillSales.set([]);
    this.loadTill();
    this.onCustomer();
    // The form opens above the lists, out of sight of a button further down.
    setTimeout(() => this.collectionBox()?.nativeElement.scrollIntoView({ block: 'center' }));
  }

  closeCollection() {
    this.stopLoading();
    this.collectionForm.set(null);
  }

  /** Asks the API 300 ms after the last key. Fewer than 2 letters bring back the newest. */
  onSearch() {
    clearTimeout(this.searchTimer);
    this.searchTimer = setTimeout(() => {
      const typed = this.colSearch.trim();
      const text = typed.length < 2 ? '' : typed;
      if (text === this.searched) return;
      this.searched = text;
      this.loadTill();
      if (this.colCustomerId) this.loadOwn();
    }, 300);
  }

  /** A new request drops the one before, so an older answer never replaces a newer one. */
  private loadTill() {
    this.tillLoad?.unsubscribe();
    this.tillLoad = this.invoiceApi.unpaid({ no_customer: true }, this.searched).subscribe({
      next: (rows) => {
        this.tillSales.set(Array.isArray(rows) ? rows : []);
        this.dropHiddenChoice();
      },
      error: () => this.invoicesFailed(),
    });
  }

  private loadOwn() {
    this.ownLoad?.unsubscribe();
    this.ownLoad = this.invoiceApi.unpaid({ customer_id: this.colCustomerId }, this.searched).subscribe({
      next: (rows) => {
        this.ownInvoices.set(Array.isArray(rows) ? rows : []);
        this.invoicesLoaded.set(true);
        this.dropHiddenChoice();
      },
      error: () => this.invoicesFailed(),
    });
  }

  /** An invoice the search took off the list must not be paid unseen. */
  private dropHiddenChoice() {
    if (!this.colInvoiceId || this.chosenInvoice()) return;
    this.colInvoiceId = '';
    this.colAmount = null;
  }

  private stopLoading() {
    clearTimeout(this.searchTimer);
    this.tillLoad?.unsubscribe();
    this.ownLoad?.unsubscribe();
  }

  private chosenInvoice(): InvoiceRow | undefined {
    return [...this.ownInvoices(), ...this.tillSales()].find((i) => i.id === this.colInvoiceId);
  }

  /** Another customer has other invoices, so the choice and its amount start over. */
  onCustomer() {
    this.colInvoiceId = '';
    this.colAmount = null;
    this.ownInvoices.set([]);
    this.invoicesLoaded.set(false);
    this.ownLoad?.unsubscribe();
    if (this.colCustomerId) this.loadOwn();
  }

  onInvoice() {
    const limit = moneyText(this.collectionLimit());
    this.colAmount = limit ? Number(limit) : null;
  }

  chosenTillSale(): boolean {
    return this.tillSales().some((i) => i.id === this.colInvoiceId);
  }

  /** Number, date and balance; for a till sale also who bought, as far as the till took it down. */
  describe(invoice: InvoiceRow): string {
    return [
      invoice.is_opening ? this.i18n.translate('party.kinds.opening_due') : invoice.invoice_no,
      this.locale.formatDate(new Date(invoice.created_at)),
      this.locale.formatCurrency(Number(invoice.balance_due)),
      ...(invoice.customer_id ? [] : [invoice.buyer_name_en, invoice.phone]),
    ].filter(Boolean).join(' · ');
  }

  taka(amount: string | number): string {
    return this.locale.formatCurrency(Number(amount));
  }

  hasRest(collection: any): boolean {
    return !collection.voided_at && Number(collection.unapplied_amount) > 0;
  }

  /** The balance of the chosen invoice, or what is left of an old collection if that is less. */
  private collectionLimit(): number {
    const invoice = this.chosenInvoice();
    const applying = this.collectionForm()?.applying;
    return Math.min(Number(invoice?.balance_due ?? 0), applying ? Number(applying.unapplied_amount) : Infinity);
  }

  private invoicesFailed() {
    this.notice.set({ text: this.i18n.translate('customers.invoicesFailed'), error: true });
  }

  submitCollection() {
    if (this.saving()) return;
    this.notice.set(null);
    const amount = moneyText(this.colAmount);
    if (!this.colCustomerId || !this.colInvoiceId || !amount) {
      this.notice.set({ text: this.i18n.translate('customers.collectionValidation'), error: true });
      return;
    }
    const max = Number(moneyText(this.collectionLimit()));
    if (Number(amount) > max) {
      this.notice.set({ text: this.i18n.translate('invoices.amountTooHigh', { max: this.taka(max) }), error: true });
      return;
    }
    const applying = this.collectionForm()?.applying;
    const values = {
      invoice_id: this.colInvoiceId,
      amount,
      ...(applying ? {} : {
        customer_id: this.colCustomerId,
        payment_method: this.colMethod,
        ...bankRef(this.colMethod, this.bankAccount),
        reference_no: this.colRef.trim() || null,
      }),
    };
    const url = applying ? `${this.base}/collections/${applying.id}/apply` : `${this.base}/collections`;
    const call = this.http.post(url, { ...values, request_id: this.colRequest.for(values) });
    this.saving.set(true);
    call.subscribe({
      next: () => {
        this.saving.set(false);
        this.closeCollection();
        this.notice.set({
          text: this.i18n.translate(applying ? 'customers.applied' : 'customers.collectionSaved'),
          error: false,
        });
        this.collectionChanged();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        if (lostResponse(err)) this.collectionChanged();
        this.notice.set({ text: apiError(err) ?? this.i18n.translate('customers.saveFailed'), error: true });
      }
    });
  }
}
