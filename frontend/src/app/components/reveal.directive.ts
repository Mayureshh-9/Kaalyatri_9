import { AfterViewInit, Directive, ElementRef, Input, OnDestroy } from '@angular/core';

export type RevealStyle = 'up' | 'fade' | 'zoom' | 'wipe' | '';

/** Animates an element in when it scrolls into view. Siblings follow each other in a short stagger. */
@Directive({ selector: '[appReveal]' })
export class RevealDirective implements AfterViewInit, OnDestroy {
  @Input() appReveal: RevealStyle = '';

  private observer?: IntersectionObserver;

  constructor(private el: ElementRef<HTMLElement>) {}

  ngAfterViewInit(): void {
    const node = this.el.nativeElement;
    node.classList.add('reveal', `reveal-${this.appReveal || 'up'}`);

    const index = node.parentElement ? Array.prototype.indexOf.call(node.parentElement.children, node) : 0;
    node.style.setProperty('--reveal-delay', `${Math.min(index, 5) * 70}ms`);

    this.observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add('visible');
            this.observer?.unobserve(entry.target);
          }
        }
      },
      { threshold: 0.08, rootMargin: '0px 0px -5% 0px' },
    );
    this.observer.observe(node);
  }

  ngOnDestroy(): void {
    this.observer?.disconnect();
  }
}
