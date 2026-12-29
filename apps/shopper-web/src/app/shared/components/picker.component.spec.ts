import { fakeAsync, TestBed, tick } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of } from 'rxjs';

import { PickerComponent } from './picker.component';

describe('PickerComponent', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [PickerComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
    });
    const fixture = TestBed.createComponent(PickerComponent<{ name: string }>);
    const asked: string[] = [];
    const picked: ({ name: string } | null)[] = [];
    fixture.componentRef.setInput('find', (q: string) => {
      asked.push(q);
      return of([{ name: 'Rahim' }, { name: 'Karim' }]);
    });
    fixture.componentRef.setInput('show', (item: { name: string }) => item.name);
    fixture.componentInstance.picked.subscribe((item) => picked.push(item));
    fixture.detectChanges();
    const input = fixture.nativeElement.querySelector('input') as HTMLInputElement;
    const type = (text: string) => {
      input.value = text;
      input.dispatchEvent(new Event('input'));
    };
    const key = (name: string) => {
      input.dispatchEvent(new KeyboardEvent('keydown', { key: name, cancelable: true }));
      fixture.detectChanges();
    };
    const options = () => fixture.nativeElement.querySelectorAll('[role="option"]').length as number;
    return { fixture, input, type, key, options, asked, picked };
  }

  it('asks the server with what is typed and picks with the keyboard', fakeAsync(() => {
    const t = make();
    t.input.dispatchEvent(new Event('focus'));
    tick();
    t.type('ka');
    tick(300);
    t.fixture.detectChanges();
    expect(t.asked).toEqual(['', 'ka']);
    expect(t.options()).toBe(2);
    t.key('ArrowDown');
    t.key('Enter');
    expect(t.picked).toEqual([{ name: 'Karim' }]);
    expect(t.input.value).toBe('Karim');
    expect(t.options()).toBe(0);
  }));

  it('clears the choice when the text is emptied, and shows a value set from outside', fakeAsync(() => {
    const t = make();
    t.fixture.componentRef.setInput('value', { name: 'Salma' });
    t.fixture.detectChanges();
    expect(t.input.value).toBe('Salma');
    t.type('');
    tick(300);
    expect(t.picked).toEqual([null]);
  }));
});
