import {
  AfterViewInit,
  Component,
  ElementRef,
  EventEmitter,
  Input,
  NgZone,
  OnChanges,
  OnDestroy,
  Output,
  ViewChild,
} from '@angular/core';

export interface CoverflowSlide {
  src: string;
  alt: string;
  title?: string;
  subtitle?: string;
  meta?: { label: string; value: string }[];
}

/**
 * A cover-flow carousel: cards fan out in 3D around the centre and can be dragged, flicked, clicked or
 * driven from the keyboard. Positions are written straight to the DOM, outside Angular's change detection,
 * so animating does not re-render the page sixty times a second.
 */
@Component({
  selector: 'app-coverflow-carousel',
  templateUrl: './coverflow-carousel.component.html',
  styleUrls: ['./coverflow-carousel.component.scss'],
})
export class CoverflowCarouselComponent implements AfterViewInit, OnChanges, OnDestroy {
  @Input() slides: CoverflowSlide[] = [];
  /** Degrees the first neighbour tilts. */
  @Input() rotate = 44;
  /** How far the first neighbour recedes, as a fraction of card width. */
  @Input() depth = 0.6;
  /** Viewer distance as a multiple of card width. Smaller is a wider lens. */
  @Input() perspective = 3;
  /** Exponent on distance. Below 1 the rake eases off as cards travel out. */
  @Input() falloff = 0.56;
  /** Opacity lost per step from the centre. */
  @Input() fade = 0.1;
  /** Any CSS length. Everything else is derived from it. */
  @Input() cardWidth = 'clamp(148px, 22vw, 260px)';
  /** Space between cards, as a fraction of card width. */
  @Input() gap = 0.05;
  @Input() loop = true;
  @Input() showCaption = false;
  @Input() showPagination = false;
  @Input() showNavigation = false;
  /** Names the carousel for assistive technology. */
  @Input() label = 'Cover carousel';
  /** Fires when the centred card is tapped (not dragged). */
  @Output() slideSelect = new EventEmitter<number>();

  @ViewChild('frame', { static: true }) frame!: ElementRef<HTMLDivElement>;

  /** Index of the card nearest the centre. Drives the caption and dots. */
  selected = 0;

  /** Fractional card index at the centre. The single source of truth for the animation. */
  private pos = 0;
  /** Where the current settle is heading. */
  private target = 0;
  private width = 0;
  private raf: number | null = null;
  private observer?: ResizeObserver;
  private drag: { id: number; x: number; pos: number; v: number; t: number; travelled: number; tapIndex: number | null } | null = null;

  constructor(private host: ElementRef<HTMLElement>, private zone: NgZone) {}

  ngAfterViewInit(): void {
    this.zone.runOutsideAngular(() => {
      const measure = () => {
        const first = this.cards()[0];
        if (!first) return;
        this.width = first.offsetWidth;
        this.paint();
      };
      measure();
      this.observer = new ResizeObserver(measure);
      this.observer.observe(this.frame.nativeElement);
    });
  }

  ngOnChanges(): void {
    this.host.nativeElement.style.setProperty('--cf-card', this.cardWidth);
    if (this.selected >= this.slides.length) this.selected = 0;
    this.paint();
  }

  ngOnDestroy(): void {
    if (this.raf !== null) cancelAnimationFrame(this.raf);
    this.observer?.disconnect();
  }

  get perspectiveLength(): string {
    return `calc(var(--cf-card) * ${this.perspective})`;
  }

  get activeSlide(): CoverflowSlide | undefined {
    return this.slides[this.selected];
  }

  goTo(index: number): void {
    const count = this.slides.length;
    // Take the shorter way round the ring rather than unwinding it.
    const target = this.loop && count ? index + Math.round((this.target - index) / count) * count : index;
    this.settle(this.clamp(target));
  }

  nudge(by: number): void {
    this.settle(this.clamp(Math.round(this.target) + by));
  }

  onKeyDown(event: KeyboardEvent): void {
    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      this.nudge(-1);
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      this.nudge(1);
    }
  }

  onPointerDown(event: PointerEvent): void {
    if (this.raf !== null) {
      cancelAnimationFrame(this.raf);
      this.raf = null;
    }
    this.frame.nativeElement.setPointerCapture(event.pointerId);
    this.target = this.pos;
    const card = (event.target as HTMLElement).closest<HTMLElement>('.cf-card');
    this.drag = {
      id: event.pointerId,
      x: event.clientX,
      pos: this.pos,
      v: 0,
      t: performance.now(),
      travelled: 0,
      tapIndex: card ? Number(card.dataset['index']) : null,
    };
  }

  onPointerMove(event: PointerEvent): void {
    const drag = this.drag;
    if (!drag || drag.id !== event.pointerId) return;
    const pitch = this.width * (1 + this.gap);
    if (!pitch) return;

    const now = performance.now();
    const previous = this.pos;
    this.pos = this.clamp(drag.pos - (event.clientX - drag.x) / pitch);
    // Cards per second, used for the flick.
    drag.v = ((this.pos - previous) / Math.max(now - drag.t, 1)) * 1000;
    drag.t = now;
    drag.travelled = Math.max(drag.travelled, Math.abs(event.clientX - drag.x));

    this.selected = this.indexAt(this.pos);
    this.paint();
  }

  // A trackpad's sideways swipe (or shift + wheel) turns the carousel, as the testimonials row does.
  // Each gesture moves one card, so a long swipe does not race through the whole ring.
  onWheel(event: WheelEvent): void {
    if (Math.abs(event.deltaX) <= Math.abs(event.deltaY) || Math.abs(event.deltaX) < 4) return;
    event.preventDefault();
    const now = performance.now();
    if (now - this.lastWheel < 450) return;
    this.lastWheel = now;
    this.nudge(event.deltaX > 0 ? 1 : -1);
  }

  private lastWheel = 0;
  onPointerUp(event: PointerEvent): void {
    const drag = this.drag;
    if (!drag || drag.id !== event.pointerId) return;
    this.drag = null;

    if (drag.travelled < 6) {
      // A tap. The centred card opens; a side card is brought to the centre first.
      if (drag.tapIndex === null || drag.tapIndex === this.selected) {
        this.slideSelect.emit(this.selected);
      } else {
        this.goTo(drag.tapIndex);
      }
      return;
    }

    // Let a flick carry a little, but never more than two cards.
    const carried = Math.max(-2, Math.min(2, drag.v * 0.18));
    this.settle(this.clamp(Math.round(this.pos + carried)));
  }

  private cards(): HTMLElement[] {
    return Array.from(this.frame.nativeElement.querySelectorAll<HTMLElement>('.cf-card'));
  }

  private indexAt(pos: number): number {
    const count = this.slides.length;
    return count ? ((Math.round(pos) % count) + count) % count : 0;
  }

  private clamp(pos: number): number {
    return this.loop ? pos : Math.max(0, Math.min(this.slides.length - 1, pos));
  }

  private settle(target: number): void {
    if (this.raf !== null) cancelAnimationFrame(this.raf);
    this.target = target;
    this.selected = this.indexAt(target);

    if (this.reduceMotion()) {
      this.pos = target;
      this.paint();
      this.raf = null;
      return;
    }

    this.zone.runOutsideAngular(() => {
      const step = () => {
        const remaining = target - this.pos;
        if (Math.abs(remaining) < 0.0004) {
          this.pos = target;
          this.paint();
          this.raf = null;
          return;
        }
        // Exponential ease-out. Simple, and it never overshoots.
        this.pos += remaining * 0.16;
        this.paint();
        this.raf = requestAnimationFrame(step);
      };
      this.raf = requestAnimationFrame(step);
    });
  }

  private reduceMotion(): boolean {
    return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  private paint(): void {
    const count = this.slides.length;
    const width = this.width;
    if (!width || !count) return;
    const pitch = width * (1 + this.gap);

    this.cards().forEach((card, index) => {
      // Fold the distance into the shorter way round the ring. This is the whole looping mechanism:
      // no cloned cards, and no shuffling of the DOM.
      let offset = index - this.pos;
      if (this.loop) {
        offset = ((offset % count) + count) % count;
        if (offset > count / 2) offset -= count;
      }

      const distance = Math.abs(offset);
      // Tilt and recession ease off as cards travel out, so the second card stays readable.
      const ramp = Math.pow(distance, this.falloff);
      // Capped short of edge-on, so a far card never turns its back.
      const tilt = Math.min(this.rotate * ramp, 82) * Math.sign(offset);

      card.style.transform =
        `translateX(calc(-50% + ${offset * pitch}px)) ` +
        `translateZ(${-this.depth * width * ramp}px) rotateY(${-tilt}deg)`;

      // A card jumps across the ring at exactly half a turn, so it must be gone by then.
      const edge = this.loop ? Math.min(1, Math.max(0, count / 2 - distance)) : 1;
      card.style.opacity = String(Math.max(0, 1 - this.fade * distance) * edge);
      card.style.zIndex = String(100 - Math.round(distance));
    });
  }
}
