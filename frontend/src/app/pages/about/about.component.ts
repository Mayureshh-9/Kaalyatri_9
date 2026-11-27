import { Component, OnInit } from '@angular/core';
import { map, tap } from 'rxjs/operators';
import { SeoService } from '../../services/seo.service';
import { SiteService } from '../../services/site.service';
import { AboutSettings } from '../../models/destination.model';

@Component({
  selector: 'app-about',
  styles: [`
    .story { columns: 1; }
    .story p { font-size: 1.1rem; }
    .story p:first-child { color: var(--ink); font-family: var(--font-serif); font-size: clamp(1.25rem, 2vw, 1.55rem); line-height: 1.45; }
    .team { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr)); gap: 18px; }
    .member { padding: 24px; background: var(--surface); border-radius: var(--radius); text-align: center; }
    .member img, .initial { width: 88px; height: 88px; margin: 0 auto 14px; border-radius: 50%; object-fit: cover; }
    .initial { display: grid; place-items: center; background: var(--night); color: var(--gold-bright); font-family: var(--font-serif); font-size: 2rem; }
    .member h3 { margin-bottom: 2px; }
    .role { display: block; color: var(--muted); font-size: 0.95rem; }
    .member a { display: block; margin-top: 6px; font-size: 0.94rem; }
    .member p { margin: 10px 0 0; font-size: 0.95rem; }
    .cta { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 18px; }
    .cta h2 { margin: 0; }
  `],
  template: `
    <ng-container *ngIf="about$ | async as about">
      <section class="page-head">
        <div class="container">
          <span class="eyebrow">{{ about.heroEyebrow }}</span>
          <h1>{{ about.heroTitle }}</h1>
          <p *ngIf="about.heroSubtitle">{{ about.heroSubtitle }}</p>
        </div>
      </section>

      <section class="section" *ngIf="paragraphs(about).length">
        <div class="container container-narrow story">
          <h2>{{ about.storyTitle }}</h2>
          <p *ngFor="let paragraph of paragraphs(about)">{{ paragraph }}</p>
        </div>
      </section>

      <section class="section section-sand" *ngIf="about.teamMembers?.length">
        <div class="container">
          <div class="section-head">
            <span class="eyebrow">{{ about.teamEyebrow }}</span>
            <h2>{{ about.teamTitle }}</h2>
          </div>
          <div class="team">
            <div class="member" *ngFor="let member of about.teamMembers">
              <img *ngIf="member.avatarUrl; else initial" [src]="member.avatarUrl | mediaUrl:'':320" [alt]="member.name" loading="lazy" />
              <ng-template #initial><div class="initial" aria-hidden="true">{{ member.name.charAt(0) }}</div></ng-template>
              <h3>{{ member.name }}</h3>
              <span class="role">{{ member.role }}</span>
              <a *ngIf="member.phone" [href]="'tel:' + member.phone">{{ member.phone }}</a>
              <a *ngIf="member.email" [href]="'mailto:' + member.email">{{ member.email }}</a>
              <p *ngIf="member.bio">{{ member.bio }}</p>
            </div>
          </div>
        </div>
      </section>

      <section class="section">
        <div class="container cta">
          <h2>Ready to plan your trip?</h2>
          <div><a class="btn btn-ink" routerLink="/tours">Browse tours</a></div>
        </div>
      </section>
    </ng-container>
  `,
})
export class AboutComponent implements OnInit {
  readonly about$ = this.site.site$.pipe(
    map((site) => site.settings.about),
    tap((about) => this.seo.set({ title: 'About Us', description: about.heroSubtitle, path: '/about' })),
  );

  constructor(private site: SiteService, private seo: SeoService) {}

  ngOnInit(): void {}

  paragraphs(about: AboutSettings): string[] {
    return (about.storyContent || '').split(/\n\s*\n/).map((text) => text.trim()).filter(Boolean);
  }
}
