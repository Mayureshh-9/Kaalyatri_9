import { Component } from '@angular/core';
import { map, tap } from 'rxjs/operators';
import { SeoService } from '../../services/seo.service';
import { SiteService } from '../../services/site.service';

@Component({
  selector: 'app-contact',
  styles: [`
    .layout { display: grid; grid-template-columns: minmax(0, 340px) minmax(0, 1fr); gap: clamp(24px, 4vw, 56px); align-items: start; }
    @media (max-width: 860px) { .layout { grid-template-columns: 1fr; } }
    .details { display: grid; gap: 22px; margin: 0; padding: 0; list-style: none; }
    .details li { display: flex; gap: 14px; }
    .details app-icon { margin-top: 3px; color: var(--gold-text); }
    .details h2 { margin: 0 0 2px; font-family: var(--font-sans); font-size: 0.94rem; font-weight: 700; }
    .details p { margin: 0; }
    .details .sub { color: var(--muted); font-size: 0.92rem; }
    .pre { white-space: pre-line; }
    .form-card { padding: clamp(20px, 3vw, 36px); background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); }
    .form-card h2 { font-size: clamp(1.5rem, 2.4vw, 1.9rem); }
  `],
  template: `
    <ng-container *ngIf="contact$ | async as contact">
      <section class="page-head">
        <div class="container">
          <span class="eyebrow">{{ contact.heroEyebrow }}</span>
          <h1>{{ contact.heroTitle }}</h1>
          <p *ngIf="contact.heroSubtitle">{{ contact.heroSubtitle }}</p>
        </div>
      </section>

      <section class="section">
        <div class="container layout">
          <ul class="details">
            <li *ngIf="contact.phonePrimary">
              <app-icon name="phone"></app-icon>
              <div>
                <h2>{{ contact.phoneTitle }}</h2>
                <p><a [href]="tel(contact.phonePrimary)">{{ contact.phonePrimary }}</a></p>
                <p class="sub" *ngIf="contact.phoneHours">{{ contact.phoneHours }}</p>
              </div>
            </li>
            <li *ngIf="contact.whatsappLink">
              <app-icon name="whatsapp"></app-icon>
              <div>
                <h2>WhatsApp</h2>
                <p><a [href]="contact.whatsappLink" target="_blank" rel="noopener">Chat with us on WhatsApp</a></p>
              </div>
            </li>
            <li *ngIf="contact.supportEmail">
              <app-icon name="mail"></app-icon>
              <div>
                <h2>{{ contact.emailTitle }}</h2>
                <p><a [href]="'mailto:' + contact.supportEmail">{{ contact.supportEmail }}</a></p>
              </div>
            </li>
            <li *ngIf="contact.helplineNumber">
              <app-icon name="support"></app-icon>
              <div>
                <h2>{{ contact.helplineTitle }}</h2>
                <p><a [href]="tel(contact.helplineNumber)">{{ contact.helplineNumber }}</a></p>
                <p class="sub" *ngIf="contact.helplineNote">{{ contact.helplineNote }}</p>
              </div>
            </li>
            <li *ngIf="contact.officeAddress">
              <app-icon name="pin"></app-icon>
              <div>
                <h2>{{ contact.officeTitle }}</h2>
                <p class="pre">{{ contact.officeAddress }}</p>
              </div>
            </li>
          </ul>

          <div class="form-card">
            <h2>Send us a message</h2>
            <app-enquiry-form></app-enquiry-form>
          </div>
        </div>
      </section>
    </ng-container>
  `,
})
export class ContactComponent {
  readonly contact$ = this.site.site$.pipe(
    map((site) => site.settings.contact),
    tap((contact) => this.seo.set({ title: 'Contact Us', description: contact.heroSubtitle, path: '/contact' })),
  );

  constructor(private site: SiteService, private seo: SeoService) {}

  tel(number?: string): string {
    return `tel:${(number || '').replace(/[^+\d]/g, '')}`;
  }
}
