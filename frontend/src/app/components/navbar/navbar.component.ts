import { Component, ElementRef, HostListener, Input, OnChanges, OnDestroy } from '@angular/core';
import { SiteService } from '../../services/site.service';
import { useBundledLogo } from '../../pipes/media-url.pipe';

type MenuName = 'destinations' | 'tours' | null;

@Component({
  selector: 'app-navbar',
  templateUrl: './navbar.component.html',
  styleUrls: ['./navbar.component.scss'],
})
export class NavbarComponent implements OnChanges, OnDestroy {
  /** True on pages whose hero photo sits behind a transparent header. */
  @Input() overlay = false;
  /** Changes on every navigation, which closes any open menu. */
  @Input() url = '';

  readonly site$ = this.site.site$;
  readonly onLogoError = useBundledLogo;
  scrolled = false;
  drawerOpen = false;
  openMenu: MenuName = null;
  menusDismissed = false;

  constructor(private site: SiteService, private host: ElementRef<HTMLElement>) {}

  ngOnChanges(): void {
    this.closeAll();
  }

  get transparent(): boolean {
    return this.overlay && !this.scrolled && !this.drawerOpen;
  }

  toggleMenu(name: MenuName, event: Event): void {
    event.stopPropagation();
    this.openMenu = this.openMenu === name ? null : name;
  }

  toggleDrawer(): void {
    this.drawerOpen = !this.drawerOpen;
    document.body.classList.toggle('no-scroll', this.drawerOpen);
  }

  closeAll(): void {
    if (this.openMenu || this.host.nativeElement.querySelector('.has-menu:hover')) {
      this.menusDismissed = true;
    }
    (document.activeElement as HTMLElement | null)?.blur?.();
    this.openMenu = null;
    this.drawerOpen = false;
    document.body.classList.remove('no-scroll');
  }

  isExternal(link?: string): boolean {
    return !!link && /^https?:/i.test(link);
  }

  telLink(phone?: string): string {
    return `tel:${(phone || '').replace(/[^+\d]/g, '')}`;
  }

  @HostListener('window:scroll')
  onScroll(): void {
    this.scrolled = window.scrollY > 24;
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: Event): void {
    if (!this.host.nativeElement.contains(event.target as Node)) {
      this.openMenu = null;
    }
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.closeAll();
  }

  ngOnDestroy(): void {
    document.body.classList.remove('no-scroll');
  }
}
