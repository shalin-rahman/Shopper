import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface BranchDto {
  id: string;
  name: string;
  code: string;
  is_main: boolean;
  is_active: boolean;
  created_at: string;
  address_en?: string | null;
  address_bn?: string | null;
  phone?: string | null;
  manager_id?: string | null;
}

export interface BranchCreate {
  name: string;
  code: string;
}

export interface BranchUpdate {
  name?: string;
  is_active?: boolean;
  /** Empty or null clears; left out keeps. */
  address_en?: string;
  address_bn?: string;
  phone?: string;
  manager_id?: string | null;
}

@Injectable({ providedIn: 'root' })
export class BranchService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api/v1/tenant/branches';

  list(): Observable<BranchDto[]> {
    return this.http.get<BranchDto[]>(this.base);
  }

  create(body: BranchCreate): Observable<BranchDto> {
    return this.http.post<BranchDto>(this.base, body);
  }

  update(id: string, body: BranchUpdate): Observable<BranchDto> {
    return this.http.patch<BranchDto>(`${this.base}/${id}`, body);
  }
}
