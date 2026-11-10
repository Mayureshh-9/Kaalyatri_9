import { Component, OnInit } from '@angular/core';
import { SeoService } from '../../services/seo.service';

@Component({
  selector: 'app-not-found',
  styles: [`
    .wrap { max-width: 620px; margin-inline: auto; text-align: center; }
    .code { color: var(--gold-text); font-family: var(--font-serif); font-size: clamp(4rem, 12vw, 7rem); line-height: 1; }
    .actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 22px; }
  `],
  template: `
    <section class="section">
      <div class="container wrap">
        <p class="code" aria-hidden="true">404</p>
        <h1>This road doesn't lead anywhere</h1>
        <p>The page you were looking for doesn't exist or has moved.</p>
        <div class="actions">
          <a class="btn btn-ink" routerLink="/">Go to the home page</a>
          <a class="btn btn-outline" routerLink="/tours">Browse tours</a>
        </div>
      </div>
    </section>
  `,
})
export class NotFoundComponent implements OnInit {
  constructor(private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.set({ title: 'Page not found', noindex: true });
  }
}
