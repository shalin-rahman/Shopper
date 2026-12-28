import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { CustomFieldsComponent, MAX_CUSTOM_FIELDS, customFields, readCustomFields } from './custom-fields.component';

describe('custom fields', () => {
  it('reads stored fields and gives them back trimmed, without unfinished rows', () => {
    expect(customFields(null)).toEqual([]);
    const fields = customFields({ Route: 'North' });
    fields.push({ name: ' Shop ', value: ' 12 ' }, { name: 'Empty', value: ' ' }, { name: '', value: 'x' });
    expect(readCustomFields(fields)).toEqual({ Route: 'North', Shop: '12' });
  });

  it('adds rows to the list of the parent, up to the most the API takes', () => {
    TestBed.configureTestingModule({
      imports: [CustomFieldsComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
    });
    const fixture = TestBed.createComponent(CustomFieldsComponent);
    const fields = Array.from({ length: MAX_CUSTOM_FIELDS - 1 }, () => ({ name: 'a', value: 'b' }));
    fixture.componentInstance.fields = fields;
    fixture.detectChanges();
    fixture.nativeElement.querySelector('button').click();
    fixture.detectChanges();
    expect(fields.length).toBe(MAX_CUSTOM_FIELDS);
    expect(fixture.nativeElement.querySelector('button')).toBeNull();
  });
});
