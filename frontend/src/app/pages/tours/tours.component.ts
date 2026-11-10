import { Component, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute, Params, Router } from '@angular/router';
import { Subject, Subscription, of } from 'rxjs';
import { catchError, debounceTime, map, switchMap, tap } from 'rxjs/operators';
import { ApiService, TourFilters } from '../../services/api.service';
import { SelectOption } from '../../components/select/select.component';
import { SeoService } from '../../services/seo.service';
import { SiteService } from '../../services/site.service';
import { TourCard } from '../../models/destination.model';

const DURATIONS: Record<string, { minDays?: number; maxDays?: number }> = {
  short: { maxDays: 4 },
  medium: { minDays: 5, maxDays: 7 },
  long: { minDays: 8 },
};
const BUDGETS: Record<string, { minPrice?: number; maxPrice?: number }> = {
  under10: { maxPrice: 10000 },
  '10to20': { minPrice: 10000, maxPrice: 20000 },
  over20: { minPrice: 20000 },
};

/** The URL holds every filter, so a filtered list can be shared or bookmarked. */
@Component({
  selector: 'app-tours',
  templateUrl: './tours.component.html',
  styleUrls: ['./tours.component.scss'],
})
export class ToursComponent implements OnInit, OnDestroy {
  readonly site$ = this.site.site$;

  tours: TourCard[] = [];
  loading = true;
  failed = false;
  filtersOpen = false;

  search = '';
  category = '';
  region = '';
  type = '';
  duration = '';
  budget = '';
  sort = '';

  readonly durationOptions: SelectOption[] = [
    { value: '', label: 'Any length' },
    { value: 'short', label: 'Up to 4 days' },
    { value: 'medium', label: '5 to 7 days' },
    { value: 'long', label: '8 days or more' },
  ];
  readonly budgetOptions: SelectOption[] = [
    { value: '', label: 'Any budget' },
    { value: 'under10', label: 'Under ₹10,000' },
    { value: '10to20', label: '₹10,000 to ₹20,000' },
    { value: 'over20', label: 'Over ₹20,000' },
  ];
  readonly typeOptions: SelectOption[] = [
    { value: '', label: 'Domestic and international' },
    { value: 'domestic', label: 'Domestic' },
    { value: 'international', label: 'International' },
  ];
  readonly sortOptions: SelectOption[] = [
    { value: '', label: 'Recommended' },
    { value: 'price_asc', label: 'Price: low to high' },
    { value: 'price_desc', label: 'Price: high to low' },
    { value: 'duration_asc', label: 'Shortest first' },
    { value: 'duration_desc', label: 'Longest first' },
  ];

  regionOptions(regions: { slug: string; name: string; packageCount: number }[]): SelectOption[] {
    if (this.cachedRegions !== regions) {
      this.cachedRegions = regions;
      this.cachedRegionOptions = [
        { value: '', label: 'All destinations' },
        ...regions.map((region) => ({ value: region.slug, label: region.name, hint: String(region.packageCount) })),
      ];
    }
    return this.cachedRegionOptions;
  }

  private cachedRegions?: unknown;
  private cachedRegionOptions: SelectOption[] = [];
  private readonly typing = new Subject<void>();
  private subscriptions = new Subscription();

  constructor(
    private api: ApiService,
    private route: ActivatedRoute,
    private router: Router,
    private seo: SeoService,
    private site: SiteService,
  ) {}

  ngOnInit(): void {
    this.seo.set({ title: 'Tour Packages', description: 'Browse all our tours, with full itineraries and clear per-person pricing.', path: '/tours' });

    this.subscriptions.add(this.route.queryParams.pipe(
      tap((params) => this.readParams(params)),
      map(() => this.apiFilters()),
      tap(() => {
        this.loading = true;
        this.failed = false;
      }),
      switchMap((filters) => this.api.getTours(filters).pipe(catchError(() => {
        this.failed = true;
        return of([] as TourCard[]);
      }))),
    ).subscribe((tours) => {
      this.tours = tours;
      this.loading = false;
    }));

    this.subscriptions.add(this.typing.pipe(debounceTime(300)).subscribe(() => this.applyFilters()));
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  onSearchTyping(): void {
    this.typing.next();
  }

  setCategory(slug: string): void {
    this.category = slug;
    this.applyFilters();
  }

  applyFilters(): void {
    const queryParams: Params = {};
    const values: Record<string, string> = {
      search: this.search.trim(), category: this.category, region: this.region, type: this.type,
      duration: this.duration, budget: this.budget, sort: this.sort,
    };
    Object.entries(values).forEach(([key, value]) => {
      if (value) queryParams[key] = value;
    });
    this.router.navigate([], { queryParams, replaceUrl: true });
  }

  clearFilters(): void {
    this.search = this.category = this.region = this.type = this.duration = this.budget = this.sort = '';
    this.applyFilters();
  }

  get activeFilterCount(): number {
    return [this.search, this.category, this.region, this.type, this.duration, this.budget].filter(Boolean).length;
  }

  private readParams(params: Params): void {
    this.search = params['search'] || '';
    this.category = params['category'] || '';
    this.region = params['region'] || '';
    this.type = params['type'] || '';
    this.duration = params['duration'] || '';
    this.budget = params['budget'] || '';
    this.sort = params['sort'] || '';
  }

  private apiFilters(): TourFilters {
    return {
      search: this.search,
      category: this.category,
      region: this.region,
      type: this.type,
      sort: this.sort,
      ...(DURATIONS[this.duration] || {}),
      ...(BUDGETS[this.budget] || {}),
    };
  }
}
