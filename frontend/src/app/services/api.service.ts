import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import {
  ApiResponse,
  BookingPayload,
  BookingReceipt,
  BookingStatus,
  PaymentCheckout,
  ContactPayload,
  HomeData,
  PolicyPage,
  RegionDetail,
  RegionSummary,
  ReviewPayload,
  SearchResults,
  TourCard,
  TourDetail,
} from '../models/destination.model';

export type TourFilters = Record<string, string | number | undefined | null>;

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly base = environment.apiBaseUrl;

  constructor(private http: HttpClient) {}

  getHome(): Observable<HomeData> {
    return this.http.get<HomeData>(`${this.base}/home`);
  }

  getRegions(type?: string): Observable<RegionSummary[]> {
    const params = type ? { type } : undefined;
    return this.http.get<RegionSummary[]>(`${this.base}/regions`, { params });
  }

  getRegion(slug: string): Observable<RegionDetail> {
    return this.http.get<RegionDetail>(`${this.base}/regions/${encodeURIComponent(slug)}`);
  }

  getTours(filters: TourFilters = {}): Observable<TourCard[]> {
    const params: Record<string, string> = {};
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        params[key] = String(value);
      }
    });
    return this.http.get<TourCard[]>(`${this.base}/tours`, { params });
  }

  getTour(slugOrId: string | number): Observable<TourDetail> {
    return this.http.get<TourDetail>(`${this.base}/tours/${encodeURIComponent(String(slugOrId))}`);
  }

  search(term: string): Observable<SearchResults> {
    return this.http.get<SearchResults>(`${this.base}/search`, { params: { q: term } });
  }

  getPolicy(slug: string): Observable<PolicyPage> {
    return this.http.get<PolicyPage>(`${this.base}/policies/${encodeURIComponent(slug)}`);
  }

  submitContact(payload: ContactPayload): Observable<ApiResponse> {
    return this.http.post<ApiResponse>(`${this.base}/contact`, payload);
  }

  createBooking(payload: BookingPayload): Observable<ApiResponse<BookingReceipt>> {
    return this.http.post<ApiResponse<BookingReceipt>>(`${this.base}/bookings`, payload);
  }

  startCheckout(payload: BookingPayload & { clientRequestId: string }): Observable<ApiResponse<PaymentCheckout>> {
    return this.http.post<ApiResponse<PaymentCheckout>>(`${this.base}/checkout/bookings`, payload);
  }

  retryPayment(reference: string, email: string): Observable<ApiResponse<PaymentCheckout>> {
    return this.http.post<ApiResponse<PaymentCheckout>>(`${this.base}/bookings/${encodeURIComponent(reference)}/payment-order`, { email });
  }

  bookingStatus(reference: string, email: string): Observable<ApiResponse<BookingStatus>> {
    // POST keeps the email out of server access logs.
    return this.http.post<ApiResponse<BookingStatus>>(`${this.base}/bookings/${encodeURIComponent(reference)}/status`, { email });
  }

  verifyPayment(body: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }): Observable<ApiResponse<BookingStatus>> {
    return this.http.post<ApiResponse<BookingStatus>>(`${this.base}/payments/verify`, body);
  }

  subscribeNewsletter(email: string): Observable<ApiResponse> {
    return this.http.post<ApiResponse>(`${this.base}/newsletter`, { email });
  }

  createReview(payload: ReviewPayload): Observable<ApiResponse> {
    return this.http.post<ApiResponse>(`${this.base}/reviews`, payload);
  }
}
