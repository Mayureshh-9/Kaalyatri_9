import { DOCUMENT } from '@angular/common';
import { Inject, Injectable } from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';
import { take } from 'rxjs/operators';
import { resolveMediaUrl } from '../pipes/media-url.pipe';
import { SiteService } from './site.service';

export interface PageMeta {
  title?: string | null;
  description?: string | null;
  image?: string | null;
  path?: string;
  jsonLd?: object | object[] | null;
  noindex?: boolean;
}

@Injectable({ providedIn: 'root' })
export class SeoService {
  constructor(
    private title: Title,
    private meta: Meta,
    private site: SiteService,
    @Inject(DOCUMENT) private document: Document,
  ) {}

  set(page: PageMeta): void {
    this.site.site$.pipe(take(1)).subscribe((site) => {
      const seo = site.settings.seo;
      const siteName = seo.siteName || 'Kaalyatri Tours & Travels';
      const title = page.title ? `${page.title} | ${siteName}` : seo.defaultTitle || siteName;
      const description = (page.description || seo.defaultDescription || '').slice(0, 300);
      const image = this.absolute(resolveMediaUrl(page.image || seo.ogImage, '', 1200));
      const url = this.document.location.origin + (page.path ?? this.document.location.pathname);

      this.title.setTitle(title);
      this.tag('name', 'description', description);
      this.tag('property', 'og:title', title);
      this.tag('property', 'og:description', description);
      this.tag('property', 'og:type', 'website');
      this.tag('property', 'og:url', url);
      this.tag('property', 'og:site_name', siteName);
      this.tag('property', 'og:image', image);
      this.tag('name', 'twitter:card', 'summary_large_image');
      this.tag('name', 'robots', page.noindex ? 'noindex' : 'index, follow');
      this.setCanonical(url);
      this.setJsonLd(page.jsonLd);
    });
  }

  private absolute(url: string): string {
    if (!url || /^https?:/i.test(url)) {
      return url;
    }
    return this.document.location.origin + (url.startsWith('/') ? url : `/${url}`);
  }

  private tag(attribute: 'name' | 'property', key: string, content: string): void {
    const selector = `${attribute}="${key}"`;
    if (content) {
      this.meta.updateTag({ [attribute]: key, content }, selector);
    } else {
      this.meta.removeTag(selector);
    }
  }

  private setCanonical(url: string): void {
    let link = this.document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
    if (!link) {
      link = this.document.createElement('link');
      link.rel = 'canonical';
      this.document.head.appendChild(link);
    }
    link.href = url;
  }

  private setJsonLd(data: PageMeta['jsonLd']): void {
    this.document.head.querySelector('script[data-page-schema]')?.remove();
    // When the server has already rendered schema for this page, avoid publishing it twice.
    if (!data) {
      return;
    }
    this.document.head.querySelectorAll('script[type="application/ld+json"]').forEach((node) => node.remove());
    const script = this.document.createElement('script');
    script.type = 'application/ld+json';
    script.setAttribute('data-page-schema', '');
    script.textContent = JSON.stringify(data);
    this.document.head.appendChild(script);
  }
}
