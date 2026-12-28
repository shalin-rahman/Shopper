import { Component, Input } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';

/** The most the API takes for one customer or supplier. */
export const MAX_CUSTOM_FIELDS = 20;

export interface CustomField { name: string; value: string; }

/** What the form shows for the stored fields of a customer, supplier or none. */
export function customFields(attributes?: Record<string, string> | null): CustomField[] {
  return Object.entries(attributes ?? {}).map(([name, value]) => ({ name, value }));
}

/** The fields as the API takes them; a row without a name or a value is left out. */
export function readCustomFields(fields: CustomField[]): Record<string, string> {
  return Object.fromEntries(
    fields.map((f) => [f.name.trim(), f.value.trim()]).filter(([name, value]) => name && value),
  );
}

/** The shop's own fields, one full row of a grid form. The parent keeps the list. */
@Component({
  selector: 'app-custom-fields',
  standalone: true,
  imports: [FormsModule, TranslocoModule],
  styles: [':host { display: block; grid-column: 1 / -1; }'],
  template: `
    <fieldset class="space-y-2">
      <legend class="field__label mb-1">{{ 'products.customFields' | transloco }}</legend>
      @for (field of fields; track field) {
        <div class="grid grid-cols-2 gap-2">
          <input [(ngModel)]="field.name" [ngModelOptions]="{ standalone: true }" type="text" maxlength="40"
            class="field__control" [placeholder]="'products.fieldName' | transloco"
            [attr.aria-label]="'products.fieldName' | transloco" />
          <input [(ngModel)]="field.value" [ngModelOptions]="{ standalone: true }" type="text" maxlength="200"
            class="field__control" [placeholder]="'products.fieldValue' | transloco"
            [attr.aria-label]="'products.fieldValue' | transloco" />
        </div>
      }
      @if (fields.length < max) {
        <button type="button" class="text-sm font-semibold text-shopper-primary underline" (click)="add()">
          {{ 'products.addField' | transloco }}
        </button>
      }
    </fieldset>
  `,
})
export class CustomFieldsComponent {
  @Input({ required: true }) fields!: CustomField[];
  readonly max = MAX_CUSTOM_FIELDS;

  add() {
    this.fields.push({ name: '', value: '' });
  }
}
