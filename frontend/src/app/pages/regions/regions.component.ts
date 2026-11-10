import { Component, OnInit } from '@angular/core';
import { ApiService } from '../../services/api.service';
import { SeoService } from '../../services/seo.service';
import { RegionSummary } from '../../models/destination.model';

@Component({
  selector: 'app-regions',
  styles: [`
    .toolbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 32px; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; }
    .search { flex: 1 1 260px; max-width: 360px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); grid-auto-rows: 330px; gap: clamp(14px, 2vw, 24px); }
  `],
  template: `
    <section class="page-head">
      <div class="container">
        <span class="eyebrow">Destinations</span>
        <h1>Where would you like to go?</h1>
        <p>Choose a destination to see what makes it special, the best time to visit, and every tour we run there.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <h2 class="visually-hidden">All destinations</h2>
        <div class="toolbar">
          <div class="chips" *ngIf="hasInternational">
            <button type="button" class="chip" [class.active]="type === 'all'" (click)="type = 'all'">All</button>
            <button type="button" class="chip" [class.active]="type === 'domestic'" (click)="type = 'domestic'">Domestic</button>
            <button type="button" class="chip" [class.active]="type === 'international'" (click)="type = 'international'">International</button>
          </div>
          <div class="search">
            <label class="visually-hidden" for="region-search">Search destinations</label>
            <input id="region-search" class="input" type="search" [(ngModel)]="query" placeholder="Search destinations" />
          </div>
        </div>

        <div class="spinner-wrap" *ngIf="loading"><div class="spinner" role="status" aria-label="Loading"></div></div>
        <div class="alert alert-error" *ngIf="failed" role="alert">We could not load destinations. Please refresh the page.</div>

        <div class="grid" *ngIf="!loading && filtered.length">
          <app-region-card *ngFor="let region of filtered" [region]="region"></app-region-card>
        </div>

        <div class="empty-state" *ngIf="!loading && !failed && !filtered.length">
          <h3>No destinations found</h3>
          <p>Try a different search, or tell us where you want to go and we will help.</p>
          <a class="btn btn-ink" routerLink="/contact">Contact us</a>
        </div>
      </div>
    </section>
  `,
})
export class RegionsComponent implements OnInit {
  regions: RegionSummary[] = [];
  loading = true;
  failed = false;
  query = '';
  type: 'all' | 'domestic' | 'international' = 'all';

  constructor(private api: ApiService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.set({ title: 'Destinations', description: 'Browse every destination we travel to and find tours in each one.' });
    this.api.getRegions().subscribe({
      next: (regions) => {
        this.regions = regions;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        this.failed = true;
      },
    });
  }

  get hasInternational(): boolean {
    return this.regions.some((region) => region.tourType === 'international');
  }

  get filtered(): RegionSummary[] {
    const term = this.query.trim().toLowerCase();
    return this.regions.filter((region) =>
      (this.type === 'all' || region.tourType === this.type) &&
      (!term || region.name.toLowerCase().includes(term) || region.country.toLowerCase().includes(term)));
  }
}
