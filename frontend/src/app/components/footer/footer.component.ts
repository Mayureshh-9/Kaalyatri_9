import { Component } from '@angular/core';
import { ApiService } from '../../services/api.service';
import { SiteService } from '../../services/site.service';
import { useBundledLogo } from '../../pipes/media-url.pipe';

@Component({
  selector: 'app-footer',
  templateUrl: './footer.component.html',
  styleUrls: ['./footer.component.scss'],
})
export class FooterComponent {
  readonly site$ = this.site.site$;
  readonly onLogoError = useBundledLogo;
  readonly year = new Date().getFullYear();
  readonly socialNames = ['instagram', 'facebook', 'twitter', 'youtube', 'linkedin'];

  email = '';
  status: 'idle' | 'loading' | 'ok' | 'error' = 'idle';
  feedback = '';

  constructor(private api: ApiService, private site: SiteService) {}

  telLink(phone?: string): string {
    return `tel:${(phone || '').replace(/[^+\d]/g, '')}`;
  }

  socialLink(links: Record<string, string | undefined> | undefined, name: string): string {
    return links?.[name] || '';
  }

  subscribe(): void {
    if (!this.email.trim()) {
      this.status = 'error';
      this.feedback = 'Please enter your email address.';
      return;
    }
    this.status = 'loading';
    this.feedback = '';
    this.api.subscribeNewsletter(this.email.trim()).subscribe({
      next: (res) => {
        this.status = 'ok';
        this.feedback = res.message || 'Thank you for subscribing!';
        this.email = '';
      },
      error: (err) => {
        this.status = 'error';
        this.feedback = err?.error?.error || 'We could not subscribe you. Please try again.';
      },
    });
  }
}
