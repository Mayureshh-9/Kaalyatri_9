import { ChangeDetectionStrategy, ChangeDetectorRef, Component, Input, OnDestroy } from '@angular/core';
import { TourCard } from '../../models/destination.model';

@Component({
  selector: 'app-tour-card',
  changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrls: ['./tour-card.component.scss'],
  template: `
    <article class="tour-card" *ngIf="tour as t">
      <a class="media" [routerLink]="['/tours', t.slug]" [attr.aria-label]="t.name" tabindex="-1"
        (mouseenter)="startSlides()" (mouseleave)="stopSlides()" (focusin)="startSlides()" (focusout)="stopSlides()">
        <img
          class="cover" [class.hidden]="slide > 0"
          [src]="t.imageUrl | mediaUrl:undefined:800"
          [srcset]="t.imageUrl | mediaSrcset:[480, 800]"
          sizes="(max-width: 700px) 100vw, 400px"
          [alt]="t.name"
          width="800" height="560"
          loading="lazy" decoding="async" />
        <!-- Itinerary photos load only after the first hover, so browsing the list stays fast. -->
        <ng-container *ngIf="activated">
          <img
            *ngFor="let photo of t.previewImages; let i = index"
            class="slide" [class.shown]="slide === i + 1"
            [src]="photo | mediaUrl:undefined:800" alt="" aria-hidden="true" decoding="async" />
        </ng-container>
        <span class="slide-dots" *ngIf="activated && t.previewImages?.length" aria-hidden="true">
          <i [class.on]="slide === 0"></i>
          <i *ngFor="let photo of t.previewImages; let i = index" [class.on]="slide === i + 1"></i>
        </span>
        <!-- Shown only in the compact card, where the meta row has no room for it. -->
        <span class="days" aria-hidden="true">
          <app-icon name="clock" size="13"></app-icon>{{ t.durationDays }} {{ t.durationDays === 1 ? 'Day' : 'Days' }}
        </span>
        <span class="tag" *ngIf="t.availability === 'sold_out'">Sold out</span>
        <span class="tag" *ngIf="t.availability === 'on_request'">On request</span>
      </a>
      <div class="body">
        <p class="meta">
          <span class="place"><app-icon name="pin" size="15"></app-icon><span>{{ t.regionName || t.location }}</span></span>
          <span class="duration"><app-icon name="clock" size="15"></app-icon>{{ t.durationDays }} {{ t.durationDays === 1 ? 'Day' : 'Days' }}</span>
          <span class="rating" *ngIf="t.reviewCount && t.reviewAverage">
            <app-icon name="star" size="15"></app-icon>{{ t.reviewAverage }} ({{ t.reviewCount }})
          </span>
        </p>
        <h3><a [routerLink]="['/tours', t.slug]">{{ t.name | namePart }}</a></h3>
        <p class="subtitle" *ngIf="t.name | namePart:'sub' as sub">{{ sub }}</p>
        <div class="foot">
          <div class="price">
            <small>From</small>
            <strong>{{ t.priceInr | inr }}</strong>
            <small>{{ t.priceNote || 'per person' }}</small>
          </div>
          <a class="link-arrow" [routerLink]="['/tours', t.slug]" [attr.aria-label]="'View ' + t.name">
            View tour <app-icon name="arrow-right" size="16"></app-icon>
          </a>
        </div>
      </div>
    </article>
  `,
})
export class TourCardComponent implements OnDestroy {
  @Input() tour?: TourCard;

  activated = false;
  slide = 0;
  private timer?: ReturnType<typeof setInterval>;

  constructor(private changes: ChangeDetectorRef) {}

  startSlides(): void {
    const count = this.tour?.previewImages?.length || 0;
    if (!count || this.timer || window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    this.activated = true;
    // The first change comes quickly, so the hover feels responsive.
    const advance = () => {
      this.slide = (this.slide + 1) % (count + 1);
      this.changes.markForCheck();
    };
    setTimeout(() => this.timer && advance(), 350);
    this.timer = setInterval(advance, 1500);
  }

  stopSlides(): void {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = undefined;
    }
    this.slide = 0;
    this.changes.markForCheck();
  }

  ngOnDestroy(): void {
    if (this.timer) clearInterval(this.timer);
  }
}
