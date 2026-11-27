import { formatDate } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { take } from 'rxjs/operators';
import { ApiService } from '../../services/api.service';
import { PaymentService } from '../../services/payment.service';
import { SelectOption } from '../../components/select/select.component';
import { SeoService } from '../../services/seo.service';
import { SiteService } from '../../services/site.service';
import {
  BookingPayload,
  BookingReceipt,
  Departure,
  PaymentCheckout,
  SiteBootstrap,
  TourCard,
  TourDetail,
} from '../../models/destination.model';

const MAX_TRAVELLERS = 20;
const PHONE_PATTERN = /^\+?[0-9][0-9\-\s()]{6,19}$/;

// Unique per booking attempt. The server uses it so a double click or a dropped connection never makes two bookings.
function newRequestId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') return crypto.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}-${Math.random().toString(36).slice(2, 12)}`;
}

@Component({
  selector: 'app-booking',
  templateUrl: './booking.component.html',
  styleUrls: ['./booking.component.scss'],
})
export class BookingComponent implements OnInit {
  readonly maxTravellers = MAX_TRAVELLERS;
  readonly minDate = this.tomorrow();

  form: FormGroup;
  tours: TourCard[] = [];
  tour?: TourDetail;
  site?: SiteBootstrap;

  loading = true;
  loadFailed = false;
  tourLoading = false;
  submitting = false;
  payingNow = false;
  errorMessage = '';
  serverErrors: Record<string, string> = {};
  receipt?: BookingReceipt;
  private tourSelectOptions: SelectOption[] = [];
  private departureSelectOptions: SelectOption[] = [];
  private requestId = newRequestId();
  private requestKey = '';

  constructor(
    private fb: FormBuilder,
    private api: ApiService,
    private route: ActivatedRoute,
    private seo: SeoService,
    private siteService: SiteService,
    private payment: PaymentService,
    private router: Router,
  ) {
    this.form = this.fb.group({
      destinationId: [null, [Validators.required]],
      departureId: [null],
      travelDate: [''],
      adults: [2, [Validators.required, Validators.min(1), Validators.max(MAX_TRAVELLERS)]],
      children: [0, [Validators.required, Validators.min(0), Validators.max(MAX_TRAVELLERS)]],
      fullName: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.required, Validators.pattern(PHONE_PATTERN)]],
      notes: [''],
      website: [''],
    });
  }

  ngOnInit(): void {
    this.seo.set({ title: 'Request a Booking', description: 'Send a booking request and our team will get back to you with availability and the final price.' });
    this.siteService.site$.pipe(take(1)).subscribe((site) => (this.site = site));

    const params = this.route.snapshot.queryParamMap;
    const adults = Number(params.get('adults') ?? params.get('travelers'));
    const children = Number(params.get('children'));
    if (adults >= 1 && adults <= MAX_TRAVELLERS) this.form.patchValue({ adults });
    if (children >= 0 && children <= MAX_TRAVELLERS) this.form.patchValue({ children });
    if (params.get('date')) this.form.patchValue({ travelDate: params.get('date') });

    const preselected = this.route.snapshot.paramMap.get('slug');
    const departure = Number(params.get('departure')) || null;

    this.form.get('destinationId')?.valueChanges.subscribe((id) => {
      if (id !== (this.tour?.id ?? null)) {
        this.onTourSelected(id);
      }
    });

    this.api.getTours().subscribe({
      next: (tours) => {
        this.tours = tours;
        this.tourSelectOptions = tours.map((item) => ({
          value: item.id,
          label: item.name,
          disabled: item.availability === 'sold_out',
          hint: item.availability === 'sold_out' ? 'Sold out' : undefined,
        }));
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        this.loadFailed = true;
      },
    });

    if (preselected) {
      this.loadTour(preselected, departure);
    }
  }

  get tourOptions(): SelectOption[] {
    return this.tourSelectOptions;
  }

  get departureOptions(): SelectOption[] {
    return this.departureSelectOptions;
  }

  get bookableDepartures(): Departure[] {
    return (this.tour?.departures || []).filter((departure) => departure.isBookable);
  }

  get selectedDeparture(): Departure | undefined {
    return this.bookableDepartures.find((departure) => departure.id === this.form.value.departureId);
  }

  get paymentsEnabled(): boolean {
    return !!this.site?.payments?.enabled;
  }

  get travellers(): number {
    return Number(this.form.value.adults || 0) + Number(this.form.value.children || 0);
  }

  get pricePerPerson(): number {
    return this.selectedDeparture?.priceInr ?? this.tour?.priceInr ?? 0;
  }

  get estimate(): number {
    return this.pricePerPerson * this.travellers;
  }

  get needsDate(): boolean {
    return !this.form.value.departureId;
  }

  get whatsappLink(): string {
    if (!this.site || !this.receipt) return '';
    return this.siteService.whatsappUrl(
      this.site,
      `Hello, I sent a booking request for ${this.receipt.destinationName}. My reference is ${this.receipt.reference}.`,
    );
  }

  onTourSelected(id: number | null): void {
    this.tour = undefined;
    this.form.patchValue({ departureId: null });
    if (id) {
      this.loadTour(id, null);
    }
  }

  changeCount(name: 'adults' | 'children', delta: number): void {
    const next = Number(this.form.value[name]) + delta;
    const minimum = name === 'adults' ? 1 : 0;
    const otherCount = this.travellers - Number(this.form.value[name]);
    if (next >= minimum && next + otherCount <= MAX_TRAVELLERS) {
      this.form.patchValue({ [name]: next });
    }
    delete this.serverErrors['adults'];
  }

  error(name: string): string {
    if (this.serverErrors[name]) return this.serverErrors[name];
    const control = this.form.get(name);
    if (!control || !control.invalid || !(control.touched || control.dirty)) return '';
    const messages: Record<string, string> = {
      destinationId: 'Please choose a tour.',
      fullName: 'Please enter your full name.',
      email: 'Please enter a valid email address.',
      phone: 'Please enter a valid phone number.',
    };
    return messages[name] || 'Please check this field.';
  }

  get dateError(): string {
    if (this.serverErrors['travelDate']) return this.serverErrors['travelDate'];
    if (this.serverErrors['departureId']) return this.serverErrors['departureId'];
    const control = this.form.get('travelDate');
    if (this.needsDate && control?.touched && !control.value) return 'Please choose your preferred date.';
    if (this.needsDate && control?.value && control.value < this.minDate) return 'Please choose a date in the future.';
    return '';
  }

  /** Form submit. With payments on, the Enter key goes to payment; otherwise it sends a request. */
  onFormSubmit(): void {
    if (this.paymentsEnabled) {
      this.payNow();
    } else {
      this.submit();
    }
  }

  /** Creates the booking awaiting payment, then opens Razorpay Checkout for its exact amount from the server. */
  payNow(): void {
    if (!this.checkForm()) return;
    const payload = this.requestPayload();
    this.payingNow = true;
    this.api.startCheckout({ ...payload, clientRequestId: this.requestIdFor(payload) }).subscribe({
      next: (res) => {
        if (!res.data) {
          this.payingNow = false;
          this.errorMessage = 'We could not start the payment. Please try again.';
          return;
        }
        this.openCheckout(res.data);
      },
      error: (err) => {
        this.payingNow = false;
        this.serverErrors = err?.error?.fields || {};
        this.errorMessage = err?.error?.error || 'We could not start the payment. Please try again.';
      },
    });
  }

  /** The request-only path, used when online payment is not available or the visitor prefers to pay later. */
  submit(): void {
    if (!this.checkForm()) return;

    this.submitting = true;
    this.api.createBooking(this.requestPayload()).subscribe({
      next: (res) => {
        this.submitting = false;
        this.receipt = res.data;
        window.scrollTo({ top: 0, behavior: 'smooth' });
      },
      error: (err) => {
        this.submitting = false;
        this.serverErrors = err?.error?.fields || {};
        this.errorMessage = err?.error?.error || 'We could not send your request. Please try again.';
      },
    });
  }

  private checkForm(): boolean {
    this.errorMessage = '';
    this.serverErrors = {};
    this.form.markAllAsTouched();

    const dateMissing = this.needsDate && (!this.form.value.travelDate || this.form.value.travelDate < this.minDate);
    if (this.form.invalid || dateMissing) {
      this.errorMessage = 'Please fix the highlighted fields.';
      return false;
    }
    return true;
  }

  private requestPayload(): BookingPayload {
    const value = this.form.value;
    return {
      destinationId: value.destinationId,
      departureId: value.departureId || null,
      travelDate: value.departureId ? null : value.travelDate,
      adults: value.adults,
      children: value.children,
      fullName: value.fullName,
      email: value.email,
      phone: value.phone,
      notes: value.notes,
      website: value.website,
    };
  }

  // Changed details start a new attempt id. Unchanged details (for example, after the window was closed) reuse it.
  private requestIdFor(payload: BookingPayload): string {
    const key = JSON.stringify(payload);
    if (key !== this.requestKey) {
      this.requestKey = key;
      this.requestId = newRequestId();
    }
    return this.requestId;
  }

  private openCheckout(checkout: PaymentCheckout): void {
    this.payment.pay(checkout).then(() => {
      // The status page shows what the server has confirmed, so the outcome here does not decide anything.
      this.payingNow = false;
      this.router.navigate(['/booking/status', checkout.reference], { state: { email: checkout.prefill.email } });
    }).catch(() => {
      this.payingNow = false;
      this.errorMessage = 'The payment window could not open. Please check your connection and try again.';
    });
  }

  private loadTour(slugOrId: string | number, departureId: number | null): void {
    this.tourLoading = true;
    this.api.getTour(slugOrId).subscribe({
      next: (tour) => {
        this.tour = tour;
        this.departureSelectOptions = [
          ...tour.departures.filter((departure) => departure.isBookable).map((departure) => ({
            value: departure.id,
            label: formatDate(departure.startDate, 'd MMM yyyy', 'en-IN'),
            hint: departure.priceInr ? `₹${Number(departure.priceInr).toLocaleString('en-IN')}` : undefined,
          })),
          { value: null, label: 'A different date' },
        ];
        this.tourLoading = false;
        const chosen = tour.departures.find((departure) => departure.id === departureId && departure.isBookable);
        // A date passed from the tour page means the visitor chose "a different date".
        const first = this.form.value.travelDate ? undefined : tour.departures.find((departure) => departure.isBookable);
        this.form.patchValue({ destinationId: tour.id, departureId: chosen?.id ?? first?.id ?? null });
        this.seo.set({ title: `Request a Booking: ${tour.name}`, noindex: true });
      },
      error: () => {
        this.tourLoading = false;
        this.errorMessage = 'We could not load that tour. Please choose one from the list.';
      },
    });
  }

  private tomorrow(): string {
    const date = new Date();
    date.setDate(date.getDate() + 1);
    const pad = (value: number) => String(value).padStart(2, '0');
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }
}
