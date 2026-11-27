import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { AdminAuthService } from './admin-auth.service';
import {
  AdminStatsSummary,
  AdminUser,
  BookingRecord,
  PaymentRecord,
  ContactRecord,
  Destination,
  GalleryItem,
  HeroBanner,
  TourCategory,
  TravelDocument,
  AllSiteSettings,
  CallEntry,
  Quotation,
  ParsedItinerary,
  TourItinerary,
  ItinerarySpot
} from '../models/destination.model';

export type ContentResource =
  | 'regions' | 'departures' | 'package-images' | 'testimonials' | 'features' | 'faqs'
  | 'reviews' | 'enquiries' | 'bookings' | 'subscribers';

export interface AdminApiResponse<T> {
  status: number;
  message?: string;
  data?: T;
  stats?: AdminStatsSummary;
  recentBookings?: BookingRecord[];
  url?: string;
  fileName?: string;
  fileSizeKb?: number;
}

@Injectable({ providedIn: 'root' })
export class AdminApiService {
  private readonly baseUrl = environment.apiBaseUrl;

  constructor(
    private http: HttpClient,
    private auth: AdminAuthService
  ) {}

  private getHeaders(): HttpHeaders {
    const token = this.auth.getToken();
    return new HttpHeaders({
      Authorization: `Bearer ${token || ''}`
    });
  }

  // ---------- Content managed through the generic admin screens ----------
  listContent(resource: ContentResource, params: Record<string, string> = {}): Observable<AdminApiResponse<any[]>> {
    return this.http.get<AdminApiResponse<any[]>>(`${this.baseUrl}/admin/${resource}`, { headers: this.getHeaders(), params });
  }

  createContent(resource: ContentResource, payload: Record<string, unknown>): Observable<AdminApiResponse<any>> {
    return this.http.post<AdminApiResponse<any>>(`${this.baseUrl}/admin/${resource}`, payload, { headers: this.getHeaders() });
  }

  updateContent(resource: ContentResource, id: number, payload: Record<string, unknown>): Observable<AdminApiResponse<any>> {
    return this.http.put<AdminApiResponse<any>>(`${this.baseUrl}/admin/${resource}/${id}`, payload, { headers: this.getHeaders() });
  }

  deleteContent(resource: ContentResource, id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/${resource}/${id}`, { headers: this.getHeaders() });
  }

  changePassword(currentPassword: string, newPassword: string): Observable<AdminApiResponse<unknown>> {
    return this.http.post<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/me/password`, { currentPassword, newPassword }, { headers: this.getHeaders() });
  }

  // ---------- Stats & Overview ----------
  getStats(): Observable<AdminApiResponse<unknown>> {
    return this.http.get<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/stats`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Media & File Upload ----------
  uploadFile(file: File, folder: 'destinations' | 'hero' | 'gallery' | 'documents' | 'itineraries' | 'spots' | 'regions' | 'packages' | 'testimonials' = 'destinations'): Observable<AdminApiResponse<unknown>> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('folder', folder);

    const token = this.auth.getToken();
    const headers = new HttpHeaders({
      Authorization: `Bearer ${token || ''}`
    });

    return this.http.post<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/upload`, formData, { headers });
  }

  // ---------- Destination Master ----------
  getDestinations(): Observable<AdminApiResponse<Destination[]>> {
    return this.http.get<AdminApiResponse<Destination[]>>(`${this.baseUrl}/admin/destinations`, {
      headers: this.getHeaders()
    });
  }

  saveDestination(payload: Partial<Destination>, id?: number): Observable<AdminApiResponse<Destination>> {
    if (id) {
      return this.http.put<AdminApiResponse<Destination>>(`${this.baseUrl}/admin/destinations/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<Destination>>(`${this.baseUrl}/admin/destinations`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteDestination(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/destinations/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Document Master ----------
  getDocuments(): Observable<AdminApiResponse<TravelDocument[]>> {
    return this.http.get<AdminApiResponse<TravelDocument[]>>(`${this.baseUrl}/admin/documents`, {
      headers: this.getHeaders()
    });
  }

  saveDocument(payload: Partial<TravelDocument>, id?: number): Observable<AdminApiResponse<TravelDocument>> {
    if (id) {
      return this.http.put<AdminApiResponse<TravelDocument>>(`${this.baseUrl}/admin/documents/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<TravelDocument>>(`${this.baseUrl}/admin/documents`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteDocument(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/documents/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Itinerary & Spot Master ----------
  getAdminItineraries(destinationId?: number | 'all'): Observable<AdminApiResponse<TourItinerary[]>> {
    let url = `${this.baseUrl}/admin/itineraries`;
    if (destinationId && destinationId !== 'all') url += `?destination_id=${destinationId}`;
    return this.http.get<AdminApiResponse<TourItinerary[]>>(url, {
      headers: this.getHeaders()
    });
  }

  getAdminItinerary(id: number): Observable<AdminApiResponse<TourItinerary>> {
    return this.http.get<AdminApiResponse<TourItinerary>>(`${this.baseUrl}/admin/itineraries/${id}`, {
      headers: this.getHeaders()
    });
  }

  saveItineraryDay(payload: Partial<TourItinerary>, id?: number): Observable<AdminApiResponse<TourItinerary>> {
    if (id) {
      return this.http.put<AdminApiResponse<TourItinerary>>(`${this.baseUrl}/admin/itineraries/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<TourItinerary>>(`${this.baseUrl}/admin/itineraries`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteItineraryDay(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/itineraries/${id}`, {
      headers: this.getHeaders()
    });
  }

  getAdminSpots(destinationId?: number | 'all', itineraryId?: number, search?: string): Observable<AdminApiResponse<ItinerarySpot[]>> {
    let url = `${this.baseUrl}/admin/spots`;
    const params: string[] = [];
    if (destinationId && destinationId !== 'all') params.push(`destination_id=${destinationId}`);
    if (itineraryId) params.push(`itinerary_id=${itineraryId}`);
    if (search) params.push(`search=${encodeURIComponent(search)}`);
    if (params.length) url += `?${params.join('&')}`;
    return this.http.get<AdminApiResponse<ItinerarySpot[]>>(url, {
      headers: this.getHeaders()
    });
  }

  createSpot(payload: Partial<ItinerarySpot>): Observable<AdminApiResponse<ItinerarySpot>> {
    return this.http.post<AdminApiResponse<ItinerarySpot>>(`${this.baseUrl}/admin/spots`, payload, {
      headers: this.getHeaders()
    });
  }

  addSpotToDay(itineraryId: number, spot: Partial<ItinerarySpot>): Observable<AdminApiResponse<ItinerarySpot>> {
    return this.http.post<AdminApiResponse<ItinerarySpot>>(`${this.baseUrl}/admin/itineraries/${itineraryId}/spots`, spot, {
      headers: this.getHeaders()
    });
  }

  updateSpot(id: number, spot: Partial<ItinerarySpot>): Observable<AdminApiResponse<ItinerarySpot>> {
    return this.http.put<AdminApiResponse<ItinerarySpot>>(`${this.baseUrl}/admin/spots/${id}`, spot, {
      headers: this.getHeaders()
    });
  }

  deleteSpot(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/spots/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- User Master ----------
  getUsers(): Observable<AdminApiResponse<AdminUser[]>> {
    return this.http.get<AdminApiResponse<AdminUser[]>>(`${this.baseUrl}/admin/users`, {
      headers: this.getHeaders()
    });
  }

  saveUser(payload: Partial<AdminUser> & { password?: string }, id?: number): Observable<AdminApiResponse<AdminUser>> {
    if (id) {
      return this.http.put<AdminApiResponse<AdminUser>>(`${this.baseUrl}/admin/users/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<AdminUser>>(`${this.baseUrl}/admin/users`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteUser(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/users/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Hero Banner Master ----------
  getBanners(): Observable<AdminApiResponse<HeroBanner[]>> {
    return this.http.get<AdminApiResponse<HeroBanner[]>>(`${this.baseUrl}/admin/banners`, {
      headers: this.getHeaders()
    });
  }

  saveBanner(payload: Partial<HeroBanner>, id?: number): Observable<AdminApiResponse<HeroBanner>> {
    if (id) {
      return this.http.put<AdminApiResponse<HeroBanner>>(`${this.baseUrl}/admin/banners/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<HeroBanner>>(`${this.baseUrl}/admin/banners`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteBanner(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/banners/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Tour Category Master ----------
  getCategories(): Observable<AdminApiResponse<TourCategory[]>> {
    return this.http.get<AdminApiResponse<TourCategory[]>>(`${this.baseUrl}/admin/categories`, {
      headers: this.getHeaders()
    });
  }

  saveCategory(payload: Partial<TourCategory>, id?: number): Observable<AdminApiResponse<TourCategory>> {
    if (id) {
      return this.http.put<AdminApiResponse<TourCategory>>(`${this.baseUrl}/admin/categories/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<TourCategory>>(`${this.baseUrl}/admin/categories`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteCategory(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/categories/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Gallery Master ----------
  getGallery(): Observable<AdminApiResponse<GalleryItem[]>> {
    return this.http.get<AdminApiResponse<GalleryItem[]>>(`${this.baseUrl}/admin/gallery`, {
      headers: this.getHeaders()
    });
  }

  saveGallery(payload: Partial<GalleryItem>, id?: number): Observable<AdminApiResponse<GalleryItem>> {
    if (id) {
      return this.http.put<AdminApiResponse<GalleryItem>>(`${this.baseUrl}/admin/gallery/${id}`, payload, {
        headers: this.getHeaders()
      });
    }
    return this.http.post<AdminApiResponse<GalleryItem>>(`${this.baseUrl}/admin/gallery`, payload, {
      headers: this.getHeaders()
    });
  }

  deleteGallery(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/gallery/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Bookings & Contacts Master ----------
  getBookings(): Observable<AdminApiResponse<BookingRecord[]>> {
    return this.http.get<AdminApiResponse<BookingRecord[]>>(`${this.baseUrl}/admin/bookings`, {
      headers: this.getHeaders()
    });
  }

  getPayments(status?: string): Observable<AdminApiResponse<PaymentRecord[]>> {
    return this.http.get<AdminApiResponse<PaymentRecord[]>>(`${this.baseUrl}/admin/payments`, {
      headers: this.getHeaders(),
      params: status ? { status } : {},
    });
  }

  refundPayment(id: number, amount: number): Observable<AdminApiResponse<BookingRecord>> {
    return this.http.post<AdminApiResponse<BookingRecord>>(
      `${this.baseUrl}/admin/payments/${id}/refund`,
      { amount },
      { headers: this.getHeaders() }
    );
  }

  updateBookingStatus(id: number, status: string): Observable<AdminApiResponse<BookingRecord>> {
    return this.http.put<AdminApiResponse<BookingRecord>>(
      `${this.baseUrl}/admin/bookings/${id}/status`,
      { status },
      { headers: this.getHeaders() }
    );
  }

  getContacts(): Observable<AdminApiResponse<ContactRecord[]>> {
    return this.http.get<AdminApiResponse<ContactRecord[]>>(`${this.baseUrl}/admin/contacts`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Page Masters & Site Settings ----------
  getSiteSettings(): Observable<AdminApiResponse<AllSiteSettings>> {
    return this.http.get<AdminApiResponse<AllSiteSettings>>(`${this.baseUrl}/settings`, {
      headers: this.getHeaders()
    });
  }

  updateSiteSetting(key: 'header' | 'footer' | 'about' | 'contact' | 'homepage' | 'seo' | 'policies', data: any): Observable<AdminApiResponse<any>> {
    return this.http.put<AdminApiResponse<any>>(
      `${this.baseUrl}/admin/settings/${key}`,
      { data },
      { headers: this.getHeaders() }
    );
  }

  // ---------- Call Entry Master ----------
  getCalls(params?: { search?: string; status?: string; callType?: string }): Observable<AdminApiResponse<CallEntry[]>> {
    let queryParams: string[] = [];
    if (params?.search) queryParams.push(`search=${encodeURIComponent(params.search)}`);
    if (params?.status) queryParams.push(`status=${encodeURIComponent(params.status)}`);
    if (params?.callType) queryParams.push(`callType=${encodeURIComponent(params.callType)}`);
    const qs = queryParams.length ? `?${queryParams.join('&')}` : '';

    return this.http.get<AdminApiResponse<CallEntry[]>>(`${this.baseUrl}/admin/calls${qs}`, {
      headers: this.getHeaders()
    });
  }

  getCallById(id: number): Observable<AdminApiResponse<CallEntry>> {
    return this.http.get<AdminApiResponse<CallEntry>>(`${this.baseUrl}/admin/calls/${id}`, {
      headers: this.getHeaders()
    });
  }

  createCall(payload: Partial<CallEntry>): Observable<AdminApiResponse<CallEntry>> {
    return this.http.post<AdminApiResponse<CallEntry>>(`${this.baseUrl}/admin/calls`, payload, {
      headers: this.getHeaders()
    });
  }

  updateCall(id: number, payload: Partial<CallEntry>): Observable<AdminApiResponse<CallEntry>> {
    return this.http.put<AdminApiResponse<CallEntry>>(`${this.baseUrl}/admin/calls/${id}`, payload, {
      headers: this.getHeaders()
    });
  }

  patchCallStatus(id: number, status: string): Observable<AdminApiResponse<CallEntry>> {
    return this.http.patch<AdminApiResponse<CallEntry>>(
      `${this.baseUrl}/admin/calls/${id}/status`,
      { status },
      { headers: this.getHeaders() }
    );
  }

  deleteCall(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/calls/${id}`, {
      headers: this.getHeaders()
    });
  }

  // ---------- Quotation Master ----------
  getQuotations(params?: { search?: string; status?: string }): Observable<AdminApiResponse<Quotation[]>> {
    let queryParams: string[] = [];
    if (params?.search) queryParams.push(`search=${encodeURIComponent(params.search)}`);
    if (params?.status) queryParams.push(`status=${encodeURIComponent(params.status)}`);
    const qs = queryParams.length ? `?${queryParams.join('&')}` : '';

    return this.http.get<AdminApiResponse<Quotation[]>>(`${this.baseUrl}/admin/quotations${qs}`, {
      headers: this.getHeaders()
    });
  }

  getQuotationById(id: number): Observable<AdminApiResponse<Quotation>> {
    return this.http.get<AdminApiResponse<Quotation>>(`${this.baseUrl}/admin/quotations/${id}`, {
      headers: this.getHeaders()
    });
  }

  createQuotation(payload: Partial<Quotation>): Observable<AdminApiResponse<Quotation>> {
    return this.http.post<AdminApiResponse<Quotation>>(`${this.baseUrl}/admin/quotations`, payload, {
      headers: this.getHeaders()
    });
  }

  updateQuotation(id: number, payload: Partial<Quotation>): Observable<AdminApiResponse<Quotation>> {
    return this.http.put<AdminApiResponse<Quotation>>(`${this.baseUrl}/admin/quotations/${id}`, payload, {
      headers: this.getHeaders()
    });
  }

  patchQuotationStatus(id: number, status: string): Observable<AdminApiResponse<Quotation>> {
    return this.http.patch<AdminApiResponse<Quotation>>(
      `${this.baseUrl}/admin/quotations/${id}/status`,
      { status },
      { headers: this.getHeaders() }
    );
  }

  deleteQuotation(id: number): Observable<AdminApiResponse<unknown>> {
    return this.http.delete<AdminApiResponse<unknown>>(`${this.baseUrl}/admin/quotations/${id}`, {
      headers: this.getHeaders()
    });
  }

  convertQuotationToBooking(id: number): Observable<AdminApiResponse<{ booking: BookingRecord; quotation: Quotation }>> {
    return this.http.post<AdminApiResponse<{ booking: BookingRecord; quotation: Quotation }>>(
      `${this.baseUrl}/admin/quotations/${id}/convert-to-booking`,
      {},
      { headers: this.getHeaders() }
    );
  }

  // ---------- Itinerary PDF Converter Utility ----------
  parseItineraryPdf(file: File): Observable<AdminApiResponse<ParsedItinerary>> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<AdminApiResponse<ParsedItinerary>>(
      `${this.baseUrl}/admin/itinerary/parse-pdf`,
      formData,
      { headers: this.getHeaders() }
    );
  }

  parseItineraryText(text: string, title?: string, fileName?: string): Observable<AdminApiResponse<ParsedItinerary>> {
    return this.http.post<AdminApiResponse<ParsedItinerary>>(
      `${this.baseUrl}/admin/itinerary/parse-text`,
      { text, title, fileName },
      { headers: this.getHeaders() }
    );
  }

  saveItineraryToDestination(payload: any): Observable<AdminApiResponse<any>> {
    return this.http.post<AdminApiResponse<any>>(
      `${this.baseUrl}/admin/itinerary/save-to-destination`,
      payload,
      { headers: this.getHeaders() }
    );
  }
}

