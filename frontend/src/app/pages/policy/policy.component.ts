import { Component, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import { ApiService } from '../../services/api.service';
import { SeoService } from '../../services/seo.service';
import { PolicyPage } from '../../models/destination.model';

@Component({
  selector: 'app-policy',
  template: `
    <div class="spinner-wrap" *ngIf="loading"><div class="spinner" role="status" aria-label="Loading"></div></div>

    <section class="section" *ngIf="notFound">
      <div class="container empty-state">
        <h1>Page not found</h1>
        <p>This page may have moved.</p>
        <a class="btn btn-ink" routerLink="/">Go to the home page</a>
      </div>
    </section>

    <ng-container *ngIf="page as p">
      <section class="page-head">
        <div class="container container-narrow"><h1>{{ p.title }}</h1></div>
      </section>
      <section class="section">
        <div class="container container-narrow">
          <p *ngFor="let paragraph of paragraphs">{{ paragraph }}</p>
        </div>
      </section>
    </ng-container>
  `,
})
export class PolicyComponent implements OnInit, OnDestroy {
  page?: PolicyPage;
  loading = true;
  notFound = false;
  private routeSubscription?: Subscription;

  constructor(private route: ActivatedRoute, private api: ApiService, private seo: SeoService) {}

  ngOnInit(): void {
    this.routeSubscription = this.route.paramMap.subscribe((params) => {
      this.loading = true;
      this.notFound = false;
      this.page = undefined;
      this.api.getPolicy(params.get('slug') || '').subscribe({
        next: (page) => {
          this.page = page;
          this.loading = false;
          this.seo.set({ title: page.title, description: page.content.slice(0, 160) });
        },
        error: () => {
          this.loading = false;
          this.notFound = true;
          this.seo.set({ title: 'Page not found', noindex: true });
        },
      });
    });
  }

  ngOnDestroy(): void {
    this.routeSubscription?.unsubscribe();
  }

  get paragraphs(): string[] {
    return (this.page?.content || '').split(/\n\s*\n/).map((text) => text.trim()).filter(Boolean);
  }
}
