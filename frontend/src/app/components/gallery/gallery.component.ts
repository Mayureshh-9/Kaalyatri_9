import { Component, HostListener, Input, OnDestroy } from '@angular/core';

export interface GalleryPhoto {
  url: string;
  caption?: string | null;
  credit?: string | null;
  sourceUrl?: string | null;
}

@Component({
  selector: 'app-gallery',
  styleUrls: ['./gallery.component.scss'],
  template: `
    <div class="grid">
      <button
        type="button"
        class="tile"
        *ngFor="let photo of photos; let i = index"
        (click)="open(i)"
        [attr.aria-label]="'View photo: ' + (photo.caption || 'gallery image')">
        <img [src]="photo.url | mediaUrl:undefined:800" [alt]="photo.caption || ''" loading="lazy" decoding="async" />
        <span class="caption" *ngIf="photo.caption">{{ photo.caption }}</span>
      </button>
    </div>

    <div class="lightbox" *ngIf="current !== null" role="dialog" aria-modal="true" aria-label="Photo viewer" (click)="close()">
      <button type="button" class="control close" (click)="close()" aria-label="Close photo viewer"><app-icon name="x" size="24"></app-icon></button>
      <button type="button" class="control prev" *ngIf="photos.length > 1" (click)="step(-1); $event.stopPropagation()" aria-label="Previous photo">
        <app-icon name="chevron-left" size="28"></app-icon>
      </button>
      <figure (click)="$event.stopPropagation()">
        <img [src]="photos[current].url | mediaUrl:undefined:1600" [alt]="photos[current].caption || ''" />
        <figcaption *ngIf="photos[current].caption">
          {{ photos[current].caption }}
          <a class="credit" *ngIf="photos[current].credit" [href]="photos[current].sourceUrl" target="_blank" rel="noopener nofollow">{{ photos[current].credit }}</a>
        </figcaption>
      </figure>
      <button type="button" class="control next" *ngIf="photos.length > 1" (click)="step(1); $event.stopPropagation()" aria-label="Next photo">
        <app-icon name="chevron-right" size="28"></app-icon>
      </button>
    </div>
  `,
})
export class GalleryComponent implements OnDestroy {
  @Input() photos: GalleryPhoto[] = [];
  current: number | null = null;

  open(index: number): void {
    this.current = index;
    document.body.classList.add('no-scroll');
  }

  close(): void {
    this.current = null;
    document.body.classList.remove('no-scroll');
  }

  step(delta: number): void {
    if (this.current !== null) {
      this.current = (this.current + delta + this.photos.length) % this.photos.length;
    }
  }

  @HostListener('document:keydown', ['$event'])
  onKey(event: KeyboardEvent): void {
    if (this.current === null) {
      return;
    }
    if (event.key === 'Escape') this.close();
    if (event.key === 'ArrowLeft') this.step(-1);
    if (event.key === 'ArrowRight') this.step(1);
  }

  ngOnDestroy(): void {
    document.body.classList.remove('no-scroll');
  }
}
