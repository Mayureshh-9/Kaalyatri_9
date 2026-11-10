import { AfterViewInit, Directive, ElementRef, Input, OnDestroy } from '@angular/core';

/** Counts a number up from zero the first time it scrolls into view. */
@Directive({ selector: '[appCountUp]' })
export class CountUpDirective implements AfterViewInit, OnDestroy {
  @Input() appCountUp = 0;
  @Input() decimals = 0;

  private observer?: IntersectionObserver;
  private frame = 0;

  constructor(private el: ElementRef<HTMLElement>) {}

  ngAfterViewInit(): void {
    const node = this.el.nativeElement;
    node.textContent = this.format(this.appCountUp);
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      return;
    }
    this.observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        this.observer?.disconnect();
        this.animate();
      }
    }, { threshold: 0.4 });
    this.observer.observe(node);
  }

  private animate(): void {
    const started = performance.now();
    const step = (now: number) => {
      const progress = Math.min(1, (now - started) / 1200);
      const eased = 1 - Math.pow(1 - progress, 3);
      this.el.nativeElement.textContent = this.format(this.appCountUp * eased);
      if (progress < 1) {
        this.frame = requestAnimationFrame(step);
      }
    };
    this.frame = requestAnimationFrame(step);
  }

  private format(value: number): string {
    return value.toFixed(this.decimals);
  }

  ngOnDestroy(): void {
    this.observer?.disconnect();
    cancelAnimationFrame(this.frame);
  }
}
