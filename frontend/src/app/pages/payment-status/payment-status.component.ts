import { Component, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { Subscription, timer } from 'rxjs';
import { take } from 'rxjs/operators';
import { BookingStatus } from '../../models/destination.model';
import { ApiService } from '../../services/api.service';
import { PaymentService } from '../../services/payment.service';
import { SeoService } from '../../services/seo.service';
import { SiteService } from '../../services/site.service';

const POLL_MS = 5000;
const POLL_LIMIT = 24; // about two minutes of checking after a payment

export type BookingState = 'paid' | 'refunded' | 'cancelled' | 'failed' | 'open' | 'confirming';

@Component({
  selector: 'app-payment-status',
  templateUrl: './payment-status.component.html',
  styleUrls: ['./payment-status.component.scss'],
})
export class PaymentStatusComponent implements OnInit, OnDestroy {
  reference = '';
  email = '';
  emailInput = '';
  booking?: BookingStatus;
  loading = false;
  paying = false;
  notFound = false;
  errorMessage = '';
  paymentsEnabled = false;

  private checks = 0;
  private poll?: Subscription;

  constructor(
    private route: ActivatedRoute,
    private api: ApiService,
    private payment: PaymentService,
    private seo: SeoService,
    private siteService: SiteService,
  ) {}

  ngOnInit(): void {
    this.seo.set({ title: 'Booking status', noindex: true });
    this.siteService.site$.pipe(take(1)).subscribe((site) => (this.paymentsEnabled = !!site.payments?.enabled));
    this.reference = (this.route.snapshot.paramMap.get('reference') || '').trim().toUpperCase();
    // The email comes from the booking page in navigation state, so it is not put in the address bar.
    const remembered = history.state?.email;
    if (typeof remembered === 'string' && remembered) {
      this.email = remembered;
      this.load();
    }
  }

  ngOnDestroy(): void {
    this.poll?.unsubscribe();
  }

  get state(): BookingState {
    const b = this.booking;
    if (!b) return 'open';
    if (b.paymentStatus === 'paid') return 'paid';
    if (b.paymentStatus === 'refunded') return 'refunded';
    if (b.status === 'cancelled') return 'cancelled';
    if (b.paymentStatus === 'failed') return 'failed';
    const orderOpen = b.payments.some((p) => p.status === 'created');
    if (b.paymentStatus === 'pending' && !orderOpen) return 'confirming';
    return 'open';
  }

  get headline(): string {
    switch (this.state) {
      case 'paid': return 'Payment received';
      case 'refunded': return 'Refund issued';
      case 'cancelled': return 'Booking cancelled';
      case 'failed': return 'Payment did not go through';
      case 'confirming': return 'Confirming your payment';
      default: return 'Complete your payment';
    }
  }

  get paidPaymentId(): string {
    return this.booking?.payments.find((p) => p.status === 'paid' || p.status === 'refunded')?.paymentId || '';
  }

  get refundedTotal(): number {
    return this.booking?.payments.reduce((sum, p) => sum + (p.status === 'refunded' ? p.amount : 0), 0) || 0;
  }

  get failureReason(): string {
    return this.booking?.payments.find((p) => p.status === 'failed')?.failureReason || '';
  }

  submitEmail(): void {
    this.notFound = false;
    this.email = this.emailInput.trim();
    if (this.email) this.load();
  }

  refresh(): void {
    this.checks = 0;
    this.load();
  }

  retryPayment(): void {
    this.paying = true;
    this.errorMessage = '';
    this.api.retryPayment(this.reference, this.email).subscribe({
      next: (res) => {
        if (!res.data) {
          this.paying = false;
          this.errorMessage = 'We could not start the payment. Please try again.';
          return;
        }
        this.payment.pay(res.data).then(() => {
          this.paying = false;
          this.refresh();
        }).catch(() => {
          this.paying = false;
          this.errorMessage = 'The payment window could not open. Please check your connection and try again.';
        });
      },
      error: (err) => {
        this.paying = false;
        this.errorMessage = err?.error?.error || 'We could not start the payment. Please try again.';
      },
    });
  }

  private load(): void {
    this.loading = true;
    this.errorMessage = '';
    this.api.bookingStatus(this.reference, this.email).subscribe({
      next: (res) => {
        this.loading = false;
        this.booking = res.data;
        this.schedulePoll();
      },
      error: (err) => {
        this.loading = false;
        if (err?.status === 404) {
          // Wrong reference or email. Ask again rather than showing anything about the booking.
          this.notFound = true;
          this.email = '';
          this.booking = undefined;
        } else {
          this.errorMessage = 'We could not load this booking. Please try again.';
        }
      },
    });
  }

  private schedulePoll(): void {
    this.poll?.unsubscribe();
    if (this.state !== 'confirming' || this.checks >= POLL_LIMIT) return;
    this.poll = timer(POLL_MS).subscribe(() => {
      this.checks += 1;
      this.load();
    });
  }
}
