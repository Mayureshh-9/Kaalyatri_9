import { ChangeDetectionStrategy, Component, Input } from '@angular/core';
import { RegionSummary } from '../../models/destination.model';

@Component({
  selector: 'app-region-card',
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [`
    :host { display: block; height: 100%; }
    a {
      position: relative;
      display: block;
      height: 100%;
      min-height: 280px;
      overflow: hidden;
      border-radius: var(--radius);
      background: var(--night);
      color: var(--white);
      text-decoration: none;
    }
    img {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 1.2s var(--ease);
    }
    a:hover img { transform: scale(1.08); }
    .text { transition: transform 0.45s var(--ease); }
    a:hover .text { transform: translateY(-6px); }
    .count::after { content: ' →'; display: inline-block; opacity: 0; transform: translateX(-6px); transition: opacity 0.3s var(--ease), transform 0.3s var(--ease); }
    a:hover .count::after { opacity: 1; transform: none; }
    a::after {
      content: '';
      position: absolute;
      inset: 0;
      background: linear-gradient(180deg, rgba(15, 12, 8, 0) 35%, rgba(15, 12, 8, 0.86) 100%);
    }
    .text { position: absolute; inset: auto 0 0; z-index: 1; padding: clamp(18px, 2vw, 26px); }
    h3 { margin: 0 0 4px; color: var(--white); font-size: clamp(1.35rem, 2vw, 1.75rem); }
    p { margin: 0; color: rgba(255, 255, 255, 0.86); font-size: 0.94rem; line-height: 1.4; }
    .count { display: block; margin-top: 8px; color: var(--gold-bright); font-size: 0.875rem; font-weight: 600; }
  `],
  template: `
    <a *ngIf="region as r" [routerLink]="['/destinations', r.slug]">
      <img
        [src]="r.imageUrl | mediaUrl:undefined:800"
        [srcset]="r.imageUrl | mediaSrcset:[480, 800, 1200]"
        [sizes]="large ? '(max-width: 800px) 100vw, 50vw' : '(max-width: 700px) 100vw, 400px'"
        [alt]="r.name"
        loading="lazy" decoding="async" />
      <div class="text">
        <h3>{{ r.name }}</h3>
        <p *ngIf="r.tagline">{{ r.tagline }}</p>
        <span class="count">
          {{ r.packageCount }} {{ r.packageCount === 1 ? 'tour' : 'tours' }}<ng-container *ngIf="r.startingPrice"> from {{ r.startingPrice | inr }}</ng-container>
        </span>
      </div>
    </a>
  `,
})
export class RegionCardComponent {
  @Input() region?: RegionSummary;
  @Input() large = false;
}
