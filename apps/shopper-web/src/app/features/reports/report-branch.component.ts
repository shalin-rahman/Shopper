import { Component, EventEmitter, OnInit, Output, inject, signal } from '@angular/core';
import { TranslocoModule } from '@ngneat/transloco';

import { BranchDto, BranchService } from '../branches/branch.service';

/** The branch of a report: nothing to choose in a shop with one. Emits '' for the whole shop. */
@Component({
  selector: 'app-report-branch',
  standalone: true,
  imports: [TranslocoModule],
  template: `
    @if (branches().length > 1) {
      <label class="field">
        <span class="field__label">{{ 'reports.books.branch' | transloco }}</span>
        <select #choice class="field__control" (change)="branchChange.emit(choice.value)">
          <option value="">{{ 'reports.books.wholeShop' | transloco }}</option>
          @for (item of branches(); track item.id) {
            <option [value]="item.id">{{ item.name }}</option>
          }
        </select>
      </label>
    }
  `,
})
export class ReportBranchComponent implements OnInit {
  @Output() readonly branchChange = new EventEmitter<string>();
  private readonly api = inject(BranchService);
  readonly branches = signal<BranchDto[]>([]);

  ngOnInit(): void {
    this.api.list().subscribe({ next: (list) => this.branches.set(list ?? []), error: () => undefined });
  }
}
