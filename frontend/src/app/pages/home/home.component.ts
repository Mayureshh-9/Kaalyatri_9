import { Component, ElementRef, HostListener, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { Router } from '@angular/router';
import { Subject, Subscription, of } from 'rxjs';
import { catchError, debounceTime, distinctUntilChanged, switchMap } from 'rxjs/operators';
import { ApiService } from '../../services/api.service';
import { CoverflowSlide } from '../../components/coverflow-carousel/coverflow-carousel.component';
import { InrPipe } from '../../pipes/format.pipes';
import { resolveMediaUrl } from '../../pipes/media-url.pipe';
import { SelectOption } from '../../components/select/select.component';
import { SeoService } from '../../services/seo.service';
import { HeroBanner, HomeData, SearchResults, TourCard } from '../../models/destination.model';

const SLIDE_INTERVAL_MS = 6500;

@Component({
  selector: 'app-home',
  templateUrl: './home.component.html',
  styleUrls: ['./home.component.scss'],
})
export class HomeComponent implements OnInit, OnDestroy {
  @ViewChild('testimonialTrack') testimonialTrack?: ElementRef<HTMLElement>;

  data?: HomeData;
  /** Built once when the data arrives, so the carousel is not re-rendered on every change check. */
  packageSlides: CoverflowSlide[] = [];
  loadFailed = false;

  slideIndex = 0;
  private slideTimer?: ReturnType<typeof setInterval>;

  // Search
  searchTerm = '';
  searchCategory = '';
  searchDuration = '';
  suggestions: SearchResults = { regions: [], packages: [] };
  suggestionsOpen = false;
  private readonly searchInput = new Subject<string>();
  private searchSubscription?: Subscription;

  tourTab: 'domestic' | 'international' = 'domestic';
  openFaq: number | null = 0;

  constructor(private api: ApiService, private router: Router, private seo: SeoService, private host: ElementRef<HTMLElement>) {}

  ngOnInit(): void {
    this.api.getHome().subscribe({
      next: (data) => {
        this.data = data;
        this.packageSlides = this.buildPackageSlides(data);
        this.startSlides();
        this.setSeo(data);
      },
      error: () => {
        this.loadFailed = true;
        this.seo.set({});
      },
    });

    this.searchSubscription = this.searchInput.pipe(
      debounceTime(220),
      distinctUntilChanged(),
      switchMap((term) => term.trim().length < 2
        ? of({ regions: [], packages: [] } as SearchResults)
        : this.api.search(term.trim()).pipe(catchError(() => of({ regions: [], packages: [] } as SearchResults)))),
    ).subscribe((results) => {
      this.suggestions = results;
      this.suggestionsOpen = results.regions.length + results.packages.length > 0;
    });
  }

  ngOnDestroy(): void {
    this.stopSlides();
    this.searchSubscription?.unsubscribe();
  }

  get banners(): HeroBanner[] {
    return this.data?.banners || [];
  }

  get activeBanner(): HeroBanner | undefined {
    return this.banners[this.slideIndex];
  }

  get activeTours(): TourCard[] {
    if (!this.data) return [];
    // The section above already shows the first six featured tours, so show different ones here.
    const shown = new Set(this.data.featuredPackages.slice(0, 6).map((tour) => tour.id));
    const tours = this.tourTab === 'domestic' ? this.data.domesticPackages : this.data.internationalPackages;
    const others = tours.filter((tour) => !shown.has(tour.id));
    return others.length ? others : tours;
  }

  get visibleCategories() {
    return (this.data?.categories || []).filter((category) => category.slug !== 'all' && category.count);
  }

  get categoryOptions(): SelectOption[] {
    return [{ value: '', label: 'Any type' }, ...this.visibleCategories.map((category) => ({ value: category.slug, label: category.name, hint: String(category.count) }))];
  }

  readonly durationOptions: SelectOption[] = [
    { value: '', label: 'Any length' },
    { value: 'short', label: 'Up to 4 days' },
    { value: 'medium', label: '5 to 7 days' },
    { value: 'long', label: '8 days or more' },
  ];

  get galleryPhotos() {
    return (this.data?.gallery || []).map((photo) => ({ url: photo.url, caption: photo.label }));
  }

  isExternalLink(link?: string): boolean {
    return !!link && /^https?:/i.test(link);
  }

  private startSlides(): void {
    const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (this.banners.length > 1 && !reducedMotion) {
      this.slideTimer = setInterval(() => {
        this.slideIndex = (this.slideIndex + 1) % this.banners.length;
      }, SLIDE_INTERVAL_MS);
    }
  }

  private stopSlides(): void {
    if (this.slideTimer) {
      clearInterval(this.slideTimer);
      this.slideTimer = undefined;
    }
  }

  goToSlide(index: number): void {
    this.slideIndex = index;
    this.stopSlides();
  }

  onSearchInput(): void {
    this.searchInput.next(this.searchTerm);
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: Event): void {
    const search = this.host.nativeElement.querySelector('.search-where');
    if (search && !search.contains(event.target as Node)) {
      this.suggestionsOpen = false;
    }
  }

  submitSearch(): void {
    this.suggestionsOpen = false;
    const queryParams: Record<string, string> = {};
    if (this.searchTerm.trim()) queryParams['search'] = this.searchTerm.trim();
    if (this.searchCategory) queryParams['category'] = this.searchCategory;
    if (this.searchDuration) queryParams['duration'] = this.searchDuration;
    this.router.navigate(['/tours'], { queryParams });
  }

  scrollTestimonials(direction: number): void {
    const track = this.testimonialTrack?.nativeElement;
    if (track) {
      track.scrollBy({ left: direction * Math.min(track.clientWidth, 440), behavior: 'smooth' });
    }
  }

  stars(rating: number): number[] {
    return Array.from({ length: Math.max(0, Math.min(5, rating || 0)) });
  }

  toggleFaq(index: number): void {
    this.openFaq = this.openFaq === index ? null : index;
  }

  openTour(index: number): void {
    const tour = this.data?.featuredPackages.slice(0, 6)[index];
    if (tour) this.router.navigate(['/tours', tour.slug]);
  }

  private buildPackageSlides(data: HomeData): CoverflowSlide[] {
    const price = new InrPipe();
    return data.featuredPackages.slice(0, 6).map((tour) => ({
      src: resolveMediaUrl(tour.imageUrl, undefined, 800),
      alt: tour.name,
      title: tour.name,
      subtitle: tour.regionName || tour.location || '',
      meta: [
        { label: 'Duration', value: `${tour.durationDays} ${tour.durationDays === 1 ? 'day' : 'days'}` },
        { label: 'From', value: `${price.transform(tour.priceInr)} per person` },
      ],
    }));
  }

  private setSeo(data: HomeData): void {
    const origin = window.location.origin;
    const schema: object[] = [{
      '@context': 'https://schema.org',
      '@type': 'TravelAgency',
      name: 'Kaalyatri Tours & Travels',
      url: origin,
      ...(data.stats.reviewsCount && data.stats.averageRating ? {
        aggregateRating: { '@type': 'AggregateRating', ratingValue: data.stats.averageRating, reviewCount: data.stats.reviewsCount },
      } : {}),
    }];
    if (data.faqs.length) {
      schema.push({
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        mainEntity: data.faqs.map((faq) => ({
          '@type': 'Question',
          name: faq.q,
          acceptedAnswer: { '@type': 'Answer', text: faq.a },
        })),
      });
    }
    this.seo.set({ path: '/', jsonLd: schema });
  }
}
