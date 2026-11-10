import { Component, OnDestroy } from '@angular/core';
import { ActivatedRoute, NavigationEnd, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { filter } from 'rxjs/operators';
import { SiteService } from './services/site.service';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss'],
})
export class AppComponent implements OnDestroy {
  readonly site$ = this.site.site$;
  isAdminRoute = false;
  overlayHeader = false;
  currentUrl = '';

  private readonly navigation: Subscription;

  constructor(private router: Router, private route: ActivatedRoute, private site: SiteService) {
    this.isAdminRoute = window.location.pathname.startsWith('/admin');
    this.navigation = this.router.events.pipe(filter((event) => event instanceof NavigationEnd)).subscribe((event) => {
      const url = (event as NavigationEnd).urlAfterRedirects;
      this.fadeInOnNewPage(url);
      this.currentUrl = url;
      this.isAdminRoute = url.startsWith('/admin');

      let child = this.route;
      while (child.firstChild) {
        child = child.firstChild;
      }
      this.overlayHeader = !!child.snapshot.data['overlayHeader'];
    });
  }

  private fadeInOnNewPage(url: string): void {
    const path = url.split(/[?#]/)[0];
    const samePage = path === this.currentUrl.split(/[?#]/)[0];
    if (samePage || !this.currentUrl || window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      return;
    }
    document.getElementById('main-content')?.animate(
      [{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }],
      { duration: 380, easing: 'cubic-bezier(0.22, 0.61, 0.36, 1)' },
    );
  }

  ngOnDestroy(): void {
    this.navigation.unsubscribe();
  }
}
