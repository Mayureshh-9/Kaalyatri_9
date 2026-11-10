import { Component, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { ApiService } from '../../services/api.service';
import { SeoService } from '../../services/seo.service';
import { RegionDetail } from '../../models/destination.model';

@Component({
  selector: 'app-region-detail',
  templateUrl: './region-detail.component.html',
  styleUrls: ['./region-detail.component.scss'],
})
export class RegionDetailComponent implements OnInit, OnDestroy {
  region?: RegionDetail;
  loading = true;
  notFound = false;
  private routeSubscription?: Subscription;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private api: ApiService,
    private seo: SeoService,
  ) {}

  ngOnInit(): void {
    this.routeSubscription = this.route.paramMap.subscribe((params) => this.load(params.get('slug') || ''));
  }

  ngOnDestroy(): void {
    this.routeSubscription?.unsubscribe();
  }

  get infoParagraphs(): string[] {
    return (this.region?.travelInfo || '').split(/\n\s*\n/).map((text) => text.trim()).filter(Boolean);
  }

  private load(slug: string): void {
    this.loading = true;
    this.notFound = false;
    this.region = undefined;

    // Older links pointed to /destinations/<package id>. Send them to the tour's new address.
    if (/^\d+$/.test(slug)) {
      this.api.getTour(slug).subscribe({
        next: (tour) => this.router.navigate(['/tours', tour.slug], { replaceUrl: true }),
        error: () => this.showNotFound(),
      });
      return;
    }

    this.api.getRegion(slug).subscribe({
      next: (region) => {
        this.region = region;
        this.loading = false;
        this.seo.set({
          title: region.metaTitle || `${region.name} Tour Packages`,
          description: region.metaDescription || region.tagline || region.description,
          image: region.imageUrl,
          path: `/destinations/${region.slug}`,
          jsonLd: {
            '@context': 'https://schema.org',
            '@type': 'BreadcrumbList',
            itemListElement: [
              { '@type': 'ListItem', position: 1, name: 'Home', item: `${window.location.origin}/` },
              { '@type': 'ListItem', position: 2, name: 'Destinations', item: `${window.location.origin}/destinations` },
              { '@type': 'ListItem', position: 3, name: region.name },
            ],
          },
        });
      },
      error: () => this.showNotFound(),
    });
  }

  private showNotFound(): void {
    this.loading = false;
    this.notFound = true;
    this.seo.set({ title: 'Destination not found', noindex: true });
  }
}
