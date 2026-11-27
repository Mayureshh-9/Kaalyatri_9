import { formatDate } from '@angular/common';
import { Component, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { ApiService } from '../../services/api.service';
import { SelectOption } from '../../components/select/select.component';
import { SeoService } from '../../services/seo.service';
import { SiteService } from '../../services/site.service';
import { Departure, SiteBootstrap, TourDetail } from '../../models/destination.model';
import { resolveMediaUrl } from '../../pipes/media-url.pipe';

export const MAX_TRAVELLERS = 20;

@Component({
  selector: 'app-tour-detail',
  templateUrl: './tour-detail.component.html',
  styleUrls: ['./tour-detail.component.scss'],
})
export class TourDetailComponent implements OnInit, OnDestroy {
  readonly maxTravellers = MAX_TRAVELLERS;

  tour?: TourDetail;
  site?: SiteBootstrap;
  loading = true;
  notFound = false;

  departureId: number | 'other' | null = null;
  preferredDate = '';
  adults = 2;
  children = 0;
  readonly minDate = this.tomorrow();

  private subscriptions = new Subscription();

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private api: ApiService,
    private seo: SeoService,
    private siteService: SiteService,
  ) {}

  ngOnInit(): void {
    this.subscriptions.add(this.siteService.site$.subscribe((site) => (this.site = site)));
    this.subscriptions.add(this.route.paramMap.subscribe((params) => this.load(params.get('slug') || '')));
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  get bookableDepartures(): Departure[] {
    return (this.tour?.departures || []).filter((departure) => departure.isBookable);
  }

  departureOptions: SelectOption[] = [];

  get selectedDeparture(): Departure | undefined {
    return this.bookableDepartures.find((departure) => departure.id === this.departureId);
  }

  get pricePerPerson(): number {
    return this.selectedDeparture?.priceInr ?? this.tour?.priceInr ?? 0;
  }

  get travellers(): number {
    return this.adults + this.children;
  }

  get estimate(): number {
    return this.pricePerPerson * this.travellers;
  }

  get isSoldOut(): boolean {
    return this.tour?.availability === 'sold_out';
  }

  get paymentsEnabled(): boolean {
    return !!this.site?.payments?.enabled;
  }

  get whatsappLink(): string {
    if (!this.site || !this.tour) return '';
    return this.siteService.whatsappUrl(this.site, `Hello, I would like to know more about the tour: ${this.tour.name}`);
  }

  get bookingQuery(): Record<string, string | number> {
    const query: Record<string, string | number> = { adults: this.adults, children: this.children };
    if (typeof this.departureId === 'number') {
      query['departure'] = this.departureId;
    } else if (this.preferredDate) {
      query['date'] = this.preferredDate;
    }
    return query;
  }

  changeAdults(delta: number): void {
    const next = this.adults + delta;
    if (next >= 1 && next + this.children <= MAX_TRAVELLERS) {
      this.adults = next;
    }
  }

  changeChildren(delta: number): void {
    const next = this.children + delta;
    if (next >= 0 && this.adults + next <= MAX_TRAVELLERS) {
      this.children = next;
    }
  }

  scrollTo(id: string): void {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  documentUrl(url: string): string {
    return resolveMediaUrl(url, '');
  }

  private tomorrow(): string {
    const date = new Date();
    date.setDate(date.getDate() + 1);
    const pad = (value: number) => String(value).padStart(2, '0');
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }

  private load(slug: string): void {
    this.loading = true;
    this.notFound = false;
    this.tour = undefined;
    this.api.getTour(slug).subscribe({
      next: (tour) => {
        // Numeric links still work, but the address bar should show the readable one.
        if (/^\d+$/.test(slug)) {
          this.router.navigate(['/tours', tour.slug], { replaceUrl: true });
        }
        this.tour = tour;
        this.loading = false;
        this.departureId = tour.departures.find((departure) => departure.isBookable)?.id ?? null;
        this.departureOptions = [
          ...tour.departures.filter((departure) => departure.isBookable).map((departure) => ({
            value: departure.id,
            label: formatDate(departure.startDate, 'd MMM yyyy', 'en-IN'),
            hint: departure.seatsLeft !== null && departure.seatsLeft !== undefined && departure.seatsLeft <= 5 ? `${departure.seatsLeft} left` : undefined,
          })),
          { value: 'other', label: 'A different date' },
        ];
        this.setSeo(tour);
      },
      error: () => {
        this.loading = false;
        this.notFound = true;
        this.seo.set({ title: 'Tour not found', noindex: true });
      },
    });
  }

  private setSeo(tour: TourDetail): void {
    const origin = window.location.origin;
    const url = `${origin}/tours/${tour.slug}`;
    this.seo.set({
      title: tour.metaTitle || tour.name,
      description: tour.metaDescription || tour.shortDescription,
      image: tour.imageUrl,
      path: `/tours/${tour.slug}`,
      jsonLd: [
        {
          '@context': 'https://schema.org',
          '@type': 'TouristTrip',
          name: tour.name,
          description: tour.shortDescription,
          url,
          touristType: tour.category,
          offers: { '@type': 'Offer', price: tour.priceInr, priceCurrency: 'INR', url },
          itinerary: {
            '@type': 'ItemList',
            itemListElement: tour.itineraries.map((day, index) => ({
              '@type': 'ListItem',
              position: index + 1,
              name: `Day ${day.day_number}: ${day.title}`,
            })),
          },
        },
        {
          '@context': 'https://schema.org',
          '@type': 'BreadcrumbList',
          itemListElement: [
            { '@type': 'ListItem', position: 1, name: 'Home', item: `${origin}/` },
            { '@type': 'ListItem', position: 2, name: 'Tours', item: `${origin}/tours` },
            { '@type': 'ListItem', position: 3, name: tour.name },
          ],
        },
      ],
    });
  }
}
