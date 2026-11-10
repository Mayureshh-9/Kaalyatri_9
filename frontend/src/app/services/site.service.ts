import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, of } from 'rxjs';
import { catchError, shareReplay } from 'rxjs/operators';
import { environment } from '../../environments/environment';
import { SiteBootstrap } from '../models/destination.model';

const EMPTY_SITE: SiteBootstrap = {
  settings: { header: {}, footer: {}, about: {}, contact: {}, homepage: {}, seo: {}, policies: { pages: [] } },
  regions: [],
  categories: [],
};

/** Header, footer and contact details. Fetched once per visit and shared by every component. */
@Injectable({ providedIn: 'root' })
export class SiteService {
  readonly site$: Observable<SiteBootstrap> = this.http.get<SiteBootstrap>(`${environment.apiBaseUrl}/site`).pipe(
    catchError(() => of(EMPTY_SITE)),
    shareReplay(1),
  );

  constructor(private http: HttpClient) {}

  whatsappUrl(site: SiteBootstrap, message: string): string {
    const link = site.settings.contact.whatsappLink;
    return link ? `${link}?text=${encodeURIComponent(message)}` : '';
  }
}
