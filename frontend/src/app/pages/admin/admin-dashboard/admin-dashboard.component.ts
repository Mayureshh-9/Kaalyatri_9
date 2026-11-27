import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { AdminAuthService } from '../../../services/admin-auth.service';
import { AdminApiService } from '../../../services/admin-api.service';
import { CrudConfig } from '../admin-crud/admin-crud.component';
import {
  BOOKINGS_CONFIG, ENQUIRIES_CONFIG, FAQS_CONFIG, FEATURES_CONFIG, HOMEPAGE_SECTIONS, POLICY_SECTIONS, REGIONS_CONFIG,
  REVIEWS_CONFIG, SEO_SECTIONS, SUBSCRIBERS_CONFIG, TESTIMONIALS_CONFIG, departuresConfig, photosConfig,
} from './content-configs';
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
  HeaderSettings,
  FooterSettings,
  AboutSettings,
  ContactSettings,
  TeamMember,
  AllSiteSettings,
  CallEntry,
  Quotation,
  TourItinerary,
  ItinerarySpot
} from '../../../models/destination.model';

type AdminTab =
  | 'regions'
  | 'departures'
  | 'package-photos'
  | 'enquiries'
  | 'reviews'
  | 'testimonials'
  | 'features'
  | 'faqs'
  | 'subscribers'
  | 'homepage-master'
  | 'seo-master'
  | 'policies-master'
  | 'account'
  | 'overview'
  | 'destinations'
  | 'itineraries'
  | 'documents'
  | 'users'
  | 'banners'
  | 'categories'
  | 'gallery'
  | 'bookings'
  | 'call-entry'
  | 'quotation'
  | 'header-master'
  | 'footer-master'
  | 'about-master'
  | 'contact-master';

// Staff with limited roles do not see or load sections their role cannot open.
const ROLE_HIDDEN_TABS: Record<string, AdminTab[]> = {
  editor: ['users', 'bookings', 'enquiries', 'call-entry', 'quotation', 'subscribers'],
  sales: [
    'users', 'destinations', 'regions', 'departures', 'package-photos', 'itineraries', 'documents', 'banners',
    'categories', 'gallery', 'reviews', 'testimonials', 'features', 'faqs', 'subscribers', 'header-master',
    'footer-master', 'about-master', 'contact-master', 'homepage-master', 'seo-master', 'policies-master',
  ],
};

@Component({
  selector: 'app-admin-dashboard',
  templateUrl: './admin-dashboard.component.html',
  styleUrls: ['./admin-dashboard.component.scss']
})
export class AdminDashboardComponent implements OnInit {
  activeTab: AdminTab = 'overview';

  readonly regionsConfig = REGIONS_CONFIG;
  readonly bookingsConfig = BOOKINGS_CONFIG;
  readonly enquiriesConfig = ENQUIRIES_CONFIG;
  readonly reviewsConfig = REVIEWS_CONFIG;
  readonly testimonialsConfig = TESTIMONIALS_CONFIG;
  readonly featuresConfig = FEATURES_CONFIG;
  readonly faqsConfig = FAQS_CONFIG;
  readonly subscribersConfig = SUBSCRIBERS_CONFIG;
  readonly homepageSections = HOMEPAGE_SECTIONS;
  readonly seoSections = SEO_SECTIONS;
  readonly policySections = POLICY_SECTIONS;
  departuresConfig: CrudConfig = departuresConfig([]);
  photosConfig: CrudConfig = photosConfig([]);
  regionOptions: { id: number; name: string }[] = [];

  passwordForm = { current: '', next: '', confirm: '' };
  changingPassword = false;
  currentAdmin: AdminUser | null = null;
  loading = false;
  toast: { message: string; type: 'success' | 'error' } | null = null;

  // Stats
  stats: AdminStatsSummary = {
    destinations: 0,
    bookings: 0,
    users: 0,
    documents: 0,
    banners: 0,
    categories: 0,
    gallery: 0,
    reviews: 0,
    subscribers: 0
  };
  recentBookings: BookingRecord[] = [];

  // Masters Data
  destinations: Destination[] = [];
  documents: TravelDocument[] = [];
  users: AdminUser[] = [];
  banners: HeroBanner[] = [];
  categories: TourCategory[] = [];
  gallery: GalleryItem[] = [];
  bookings: BookingRecord[] = [];
  payments: PaymentRecord[] = [];
  paymentFilter = 'all';
  paymentsLoading = false;
  refundingId: number | null = null;
  refundAmount = 0;
  refunding = false;
  contacts: ContactRecord[] = [];
  calls: CallEntry[] = [];
  quotations: Quotation[] = [];

  // Search & Filters
  searchTerm = '';
  categoryFilter = 'all';
  callSearch = '';
  callStatusFilter = 'all';
  callTypeFilter = 'all';
  quoteSearch = '';
  quoteStatusFilter = 'all';

  // Modals state
  modalOpen = false;
  modalMode: 'create' | 'edit' = 'create';
  activeModal: AdminTab | null = null;
  uploading = false;
  quotePreviewModalOpen = false;
  selectedQuotation: Quotation | null = null;

  // Active form objects
  destForm: Partial<Destination> = {};
  docForm: Partial<TravelDocument> = {};
  userForm: Partial<AdminUser> & { password?: string } = {};
  bannerForm: Partial<HeroBanner> = {};
  categoryForm: Partial<TourCategory> = {};
  galleryForm: Partial<GalleryItem> = {};
  callForm: Partial<CallEntry> = {};
  quoteForm: Partial<Quotation> = {};

  // Itinerary Master & Spot Master State
  itineraries: TourItinerary[] = [];
  allItineraries: TourItinerary[] = [];
  spots: ItinerarySpot[] = [];
  allSpots: ItinerarySpot[] = [];
  selectedItinDestinationId: number | 'all' = 'all';
  selectedItinDestination: Destination | null = null;
  loadingItineraries = false;
  loadingSpots = false;
  itinSubTab: 'days' | 'spots' = 'days';
  itinSearchTerm = '';
  spotSearchTerm = '';

  // Spot modal linkage helpers
  spotModalDestId: number | null = null;
  spotModalItinId: number | null = null;

  // Itinerary Day Modal State
  itinModalOpen = false;
  itinModalMode: 'create' | 'edit' = 'create';
  itinForm: Partial<TourItinerary> = {};
  itinDayPreview: string | null = null;

  // Spot Modal State (Spot within Day)
  spotModalOpen = false;
  spotModalMode: 'create' | 'edit' = 'create';
  spotForm: Partial<ItinerarySpot> = {};
  selectedDayForSpot: TourItinerary | null = null;
  spotPhotoPreview: string | null = null;

  get filteredItineraries(): TourItinerary[] {
    let list = this.itineraries;
    if (this.selectedItinDestinationId && this.selectedItinDestinationId !== 'all') {
      const destIdNum = Number(this.selectedItinDestinationId);
      list = list.filter(d => (d.destinationId || d.destination_id) === destIdNum);
    }
    if (this.itinSearchTerm) {
      const q = this.itinSearchTerm.toLowerCase();
      list = list.filter(d =>
        (d.title || '').toLowerCase().includes(q) ||
        (d.destinationName || '').toLowerCase().includes(q) ||
        (d.description || '').toLowerCase().includes(q) ||
        (d.activityType || '').toLowerCase().includes(q) ||
        (d.stay || '').toLowerCase().includes(q) ||
        (d.meals || '').toLowerCase().includes(q)
      );
    }
    return list;
  }

  get filteredSpots(): ItinerarySpot[] {
    let list = this.spots;
    if (this.selectedItinDestinationId && this.selectedItinDestinationId !== 'all') {
      const destIdNum = Number(this.selectedItinDestinationId);
      list = list.filter(s => (s.destinationId || s.destination_id) === destIdNum);
    }
    if (this.spotSearchTerm) {
      const q = this.spotSearchTerm.toLowerCase();
      list = list.filter(s =>
        (s.name || '').toLowerCase().includes(q) ||
        (s.description || '').toLowerCase().includes(q) ||
        (s.destinationName || '').toLowerCase().includes(q) ||
        (s.dayTitle || '').toLowerCase().includes(q) ||
        (s.activityTag || '').toLowerCase().includes(q) ||
        (s.bestTime || '').toLowerCase().includes(q)
      );
    }
    return list;
  }

  get inclusionsText(): string {
    return (this.destForm?.inclusions || []).join('\n');
  }

  set inclusionsText(value: string) {
    this.destForm.inclusions = value.split('\n');
  }

  get exclusionsText(): string {
    return (this.destForm?.exclusions || []).join('\n');
  }

  set exclusionsText(value: string) {
    this.destForm.exclusions = value.split('\n');
  }

  get availableDaysForSpotModal(): TourItinerary[] {
    if (!this.spotModalDestId) return this.allItineraries;
    return this.allItineraries.filter(d => (d.destinationId || d.destination_id) === Number(this.spotModalDestId));
  }

  get highlightsString(): string {
    return (this.destForm?.highlights || []).join('|');
  }

  setHighlightsString(val: string): void {
    if (!this.destForm) this.destForm = {};
    this.destForm.highlights = val ? val.split('|').map(s => s.trim()).filter(Boolean) : [];
  }

  // Image upload and instant preview states
  destPreview: string | null = null;
  bannerPreview: string | null = null;
  galleryPreview: string | null = null;
  uploadStatus: { [folder: string]: 'idle' | 'uploading' | 'success' | 'error' } = {};
  uploadProgressName = '';

  // Preloaded Travel Library Samples for instant 1-click selection
  readonly sampleDestImages = [
    { name: 'Kedarnath', url: 'assets/images/destinations/kedarnath.jpg' },
    { name: 'Badrinath', url: 'assets/images/destinations/badrinath.jpg' },
    { name: 'Varanasi', url: 'assets/images/destinations/varanasi.jpg' },
    { name: 'Taj Mahal', url: 'assets/images/destinations/taj-mahal.jpg' },
    { name: 'Jaipur', url: 'assets/images/destinations/jaipur.jpg' },
    { name: 'Udaipur', url: 'assets/images/destinations/udaipur.jpg' },
    { name: 'Kerala', url: 'assets/images/destinations/kerala.jpg' },
    { name: 'Kashmir', url: 'assets/images/destinations/kashmir.jpg' },
    { name: 'Goa', url: 'assets/images/destinations/goa.jpg' },
    { name: 'Ladakh', url: 'assets/images/destinations/ladakh.jpg' },
    { name: 'Hampi', url: 'assets/images/destinations/hampi.jpg' },
    { name: 'Amritsar', url: 'assets/images/destinations/amritsar.jpg' },
    { name: 'Puri', url: 'assets/images/destinations/puri.jpg' },
    { name: 'Dwarka', url: 'assets/images/destinations/dwarka.jpg' },
    { name: 'Manali', url: 'assets/images/destinations/manali.jpg' },
  ];

  // Page Masters & Settings State
  savingSettings = false;
  headerLogoPreview: string | null = null;
  footerLogoPreview: string | null = null;

  headerSettings: HeaderSettings = {
    logoUrl: 'assets/Kaalyatri.jpeg',
    brandPrefix: 'Kaal',
    brandAccent: 'Yatri',
    tagline: '',
    ctaText: 'Book a Trip',
    ctaLink: '/book',
    supportPhone: '',
    announcement: '',
    showAnnouncement: false
  };

  footerSettings: FooterSettings = {
    logoUrl: 'assets/Kaalyatri.jpeg',
    brandPrefix: 'Kaal',
    brandAccent: 'Yatri',
    tagline: '',
    description: "India's premier travel agency delivering sacred pilgrimages, royal heritage expeditions, and unforgettable journeys across India.",
    officeAddress: 'Tower B, Bandra-Kurla Complex, Mumbai 400051, India',
    contactEmail: 'common@convis.ai',
    contactPhone: '+91 98765 43210',
    copyrightText: 'KaalYatri Tourism Pvt. Ltd.',
    bottomNote: 'Crafted with devotion & passion in India',
    socialLinks: {
      instagram: 'https://instagram.com/kaalyatri',
      facebook: 'https://facebook.com/kaalyatri',
      twitter: 'https://twitter.com/kaalyatri',
      youtube: 'https://youtube.com/kaalyatri'
    }
  };

  aboutSettings: AboutSettings = {
    heroEyebrow: 'About Us',
    heroTitle: 'We are KaalYatri.',
    heroSubtitle: 'A dedicated team of travel artisans. We believe personalized and spiritually elevated journeys are the finest way to experience incredible India.',
    storyTitle: 'Our story',
    storyContent: '',
    teamEyebrow: 'Our team',
    teamTitle: 'The people behind KaalYatri',
    teamMembers: []
  };

  contactSettings: ContactSettings = {
    heroEyebrow: 'Contact',
    heroTitle: 'Get in touch with us.',
    heroSubtitle: 'Have questions about an upcoming yatra? Need a customized family expedition? Drop us a note and our travel experts will respond within 24 hours.',
    officeTitle: 'Our Office',
    officeAddress: 'Tower B, Bandra-Kurla Complex\nMumbai 400051, India',
    emailTitle: 'Email Support',
    supportEmail: 'common@convis.ai',
    phoneTitle: 'Direct Line',
    phonePrimary: '+91 98765 43210',
    phoneHours: 'Monday to Saturday, 9 AM to 8 PM',
    helplineTitle: 'Help Line (24 hours)',
    helplineNumber: '+91 11000 00000',
    helplineNote: 'Open 24/7 round-the-clock for our travelers on the road',
    whatsappNumber: '+91 98765 43210'
  };

  readonly sampleHeroImages = [
    { name: 'Kedarnath', url: 'assets/images/hero/kedarnath.jpg' },
    { name: 'Badrinath', url: 'assets/images/hero/badrinath.jpg' },
    { name: 'Varanasi', url: 'assets/images/hero/varanasi.jpg' },
    { name: 'Taj Mahal', url: 'assets/images/hero/taj-mahal.jpg' },
    { name: 'Kerala', url: 'assets/images/hero/kerala.jpg' },
    { name: 'Jaipur', url: 'assets/images/hero/jaipur.jpg' },
  ];

  readonly sampleGalleryImages = [
    { name: 'Kedarnath', url: 'assets/images/gallery/kedarnath.jpg' },
    { name: 'Ganga Aarti', url: 'assets/images/gallery/ganga-aarti.jpg' },
    { name: 'Taj Mahal', url: 'assets/images/gallery/taj-mahal.jpg' },
    { name: 'Alleppey', url: 'assets/images/gallery/alleppey.jpg' },
    { name: 'Dal Lake', url: 'assets/images/gallery/dal-lake.jpg' },
    { name: 'Amber Fort', url: 'assets/images/gallery/amber-fort.jpg' },
    { name: 'Golden Temple', url: 'assets/images/gallery/golden-temple.jpg' },
    { name: 'Hampi', url: 'assets/images/gallery/hampi.jpg' },
  ];

  // Delete modal state
  deleteConfirmOpen = false;
  deleteTarget: { type: string; id: number; name: string } | null = null;

  constructor(
    private auth: AdminAuthService,
    private api: AdminApiService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.currentAdmin = this.auth.currentAdminValue;
    this.loadStats();
    this.loadAllMasters();
    this.loadSiteSettings();
  }

  canSee(tab: AdminTab): boolean {
    return !(ROLE_HIDDEN_TABS[this.currentAdmin?.role || 'admin'] || []).includes(tab);
  }

  get roleLabel(): string {
    return { admin: 'Administrator', editor: 'Content editor', sales: 'Sales team' }[this.currentAdmin?.role || 'admin'];
  }

  changePassword(): void {
    if (this.passwordForm.next.length < 8) {
      this.showToast('Your new password must be at least 8 characters.', 'error');
      return;
    }
    if (this.passwordForm.next !== this.passwordForm.confirm) {
      this.showToast('The new passwords do not match.', 'error');
      return;
    }
    this.changingPassword = true;
    this.api.changePassword(this.passwordForm.current, this.passwordForm.next).subscribe({
      next: (res) => {
        this.changingPassword = false;
        this.passwordForm = { current: '', next: '', confirm: '' };
        this.showToast(res.message || 'Your password has been changed.', 'success');
      },
      error: (err) => {
        this.changingPassword = false;
        this.showToast(err.error?.message || 'Your password could not be changed.', 'error');
      }
    });
  }

  private loadRegionOptions(): void {
    this.api.listContent('regions').subscribe({
      next: (res) => (this.regionOptions = (res.data || []).map((region) => ({ id: region.id, name: region.name }))),
      error: () => {}
    });
  }

  private rebuildTourConfigs(): void {
    const tours = this.destinations.map((tour) => ({ value: tour.id, label: tour.name }));
    this.departuresConfig = departuresConfig(tours);
    this.photosConfig = photosConfig(tours);
  }

  setTab(tab: AdminTab): void {
    if (!this.canSee(tab)) return;
    this.activeTab = tab;
    this.searchTerm = '';
    this.categoryFilter = 'all';
    if (tab === 'destinations' && this.destinations.length === 0) this.loadDestinations();
    if (tab === 'itineraries') {
      if (this.allItineraries.length === 0) {
        this.loadItineraries('all');
        this.loadSpots('all');
      }
    }
    if (tab === 'documents' && this.documents.length === 0) this.loadDocuments();
    if (tab === 'users' && this.users.length === 0) this.loadUsers();
    if (tab === 'banners' && this.banners.length === 0) this.loadBanners();
    if (tab === 'categories' && this.categories.length === 0) this.loadCategories();
    if (tab === 'gallery' && this.gallery.length === 0) this.loadGallery();
    if (tab === 'bookings' && this.bookings.length === 0) this.loadBookings();
    if (tab === 'bookings') this.loadPayments();
    if (tab === 'call-entry') this.loadCalls();
    if (tab === 'quotation') this.loadQuotations();
  }

  showToast(message: string, type: 'success' | 'error' = 'success'): void {
    this.toast = { message, type };
    setTimeout(() => {
      this.toast = null;
    }, 4000);
  }

  logout(): void {
    this.auth.logout();
  }

  // ── Loaders ──────────────────────────────────────────────
  loadStats(): void {
    this.api.getStats().subscribe({
      next: (res) => {
        if (res.stats) this.stats = res.stats;
        if (res.recentBookings) this.recentBookings = res.recentBookings;
      },
      error: () => {}
    });
  }

  loadAllMasters(): void {
    this.loadDestinations();
    this.loadCategories();
    this.loadRegionOptions();
    if (this.canSee('itineraries')) {
      this.loadItineraries('all');
      this.loadSpots('all');
      this.loadDocuments();
      this.loadBanners();
      this.loadGallery();
    }
    if (this.canSee('users')) this.loadUsers();
    if (this.canSee('bookings')) {
      this.loadBookings();
      this.loadCalls();
      this.loadQuotations();
    }
    this.loadSiteSettings();
  }

  loadSiteSettings(): void {
    this.api.getSiteSettings().subscribe({
      next: (res) => {
        if (res.data) {
          if (res.data.header) this.headerSettings = { ...this.headerSettings, ...res.data.header };
          if (res.data.footer) {
            this.footerSettings = {
              ...this.footerSettings,
              ...res.data.footer,
              socialLinks: { ...this.footerSettings.socialLinks, ...(res.data.footer.socialLinks || {}) }
            };
          }
          if (res.data.about) {
            this.aboutSettings = {
              ...this.aboutSettings,
              ...res.data.about,
              teamMembers: res.data.about.teamMembers || []
            };
          }
          if (res.data.contact) this.contactSettings = { ...this.contactSettings, ...res.data.contact };
        }
      },
      error: () => {}
    });
  }

  loadDestinations(): void {
    this.api.getDestinations().subscribe({
      next: (res) => {
        if (res.data) this.destinations = res.data;
          this.rebuildTourConfigs();
      }
    });
  }

  loadDocuments(): void {
    this.api.getDocuments().subscribe({
      next: (res) => {
        if (res.data) this.documents = res.data;
      }
    });
  }

  loadUsers(): void {
    this.api.getUsers().subscribe({
      next: (res) => {
        if (res.data) this.users = res.data;
      }
    });
  }

  loadBanners(): void {
    this.api.getBanners().subscribe({
      next: (res) => {
        if (res.data) this.banners = res.data;
      }
    });
  }

  loadCategories(): void {
    this.api.getCategories().subscribe({
      next: (res) => {
        if (res.data) this.categories = res.data;
      }
    });
  }

  loadGallery(): void {
    this.api.getGallery().subscribe({
      next: (res) => {
        if (res.data) this.gallery = res.data;
      }
    });
  }

  loadBookings(): void {
    this.api.getBookings().subscribe({
      next: (res) => {
        if (res.data) this.bookings = res.data;
      }
    });
  }

  loadCalls(): void {
    this.api.getCalls({
      search: this.callSearch,
      status: this.callStatusFilter !== 'all' ? this.callStatusFilter : undefined,
      callType: this.callTypeFilter !== 'all' ? this.callTypeFilter : undefined
    }).subscribe({
      next: (res) => {
        if (res.data) this.calls = res.data;
      }
    });
  }

  loadQuotations(): void {
    this.api.getQuotations({
      search: this.quoteSearch,
      status: this.quoteStatusFilter !== 'all' ? this.quoteStatusFilter : undefined
    }).subscribe({
      next: (res) => {
        if (res.data) this.quotations = res.data;
      }
    });
  }

  // ── Filtered Getters for Calls & Quotes ───────────────────
  get filteredCalls(): CallEntry[] {
    return this.calls.filter((c) => {
      const matchSearch =
        !this.callSearch ||
        c.callerName.toLowerCase().includes(this.callSearch.toLowerCase()) ||
        c.phone.includes(this.callSearch) ||
        c.callNumber.toLowerCase().includes(this.callSearch.toLowerCase()) ||
        (c.city && c.city.toLowerCase().includes(this.callSearch.toLowerCase())) ||
        (c.destinationName && c.destinationName.toLowerCase().includes(this.callSearch.toLowerCase()));

      const matchStatus = this.callStatusFilter === 'all' || c.callStatus === this.callStatusFilter;
      const matchType = this.callTypeFilter === 'all' || c.callType === this.callTypeFilter;
      return matchSearch && matchStatus && matchType;
    });
  }

  get filteredQuotations(): Quotation[] {
    return this.quotations.filter((q) => {
      const matchSearch =
        !this.quoteSearch ||
        q.customerName.toLowerCase().includes(this.quoteSearch.toLowerCase()) ||
        q.customerPhone.includes(this.quoteSearch) ||
        q.quotationNo.toLowerCase().includes(this.quoteSearch.toLowerCase()) ||
        q.packageName.toLowerCase().includes(this.quoteSearch.toLowerCase());

      const matchStatus = this.quoteStatusFilter === 'all' || q.status === this.quoteStatusFilter;
      return matchSearch && matchStatus;
    });
  }

  // ── Call & Quotation KPI Metrics ──────────────────────────
  get newLeadsCount(): number {
    return this.calls.filter(c => c.callStatus === 'New Lead').length;
  }

  get followupCallsCount(): number {
    return this.calls.filter(c => c.callStatus === 'Follow-up' || c.callStatus === 'Callback Scheduled').length;
  }

  get convertedCallsCount(): number {
    return this.calls.filter(c => c.callStatus === 'Converted' || c.callStatus === 'Quotation Sent').length;
  }

  get activeQuotesCount(): number {
    return this.quotations.filter(q => q.status === 'Draft' || q.status === 'Sent' || q.status === 'Approved').length;
  }

  get convertedQuotesCount(): number {
    return this.quotations.filter(q => q.status === 'Converted to Booking').length;
  }

  get totalPipelineValue(): number {
    return this.quotations.reduce((sum, q) => sum + (q.grandTotal || 0), 0);
  }

  // ── Filtered Getters ────────────────────────────────────
  get filteredDestinations(): Destination[] {
    return this.destinations.filter((d) => {
      const matchCat = this.categoryFilter === 'all' || d.category === this.categoryFilter;
      const matchSearch =
        !this.searchTerm ||
        d.name.toLowerCase().includes(this.searchTerm.toLowerCase()) ||
        (d.location && d.location.toLowerCase().includes(this.searchTerm.toLowerCase())) ||
        d.era.toLowerCase().includes(this.searchTerm.toLowerCase());
      return matchCat && matchSearch;
    });
  }

  get filteredDocuments(): TravelDocument[] {
    return this.documents.filter((doc) => {
      return (
        !this.searchTerm ||
        doc.title.toLowerCase().includes(this.searchTerm.toLowerCase()) ||
        doc.documentType.toLowerCase().includes(this.searchTerm.toLowerCase()) ||
        doc.fileName.toLowerCase().includes(this.searchTerm.toLowerCase())
      );
    });
  }

  get filteredUsers(): AdminUser[] {
    return this.users.filter((u) => {
      return (
        !this.searchTerm ||
        u.fullName.toLowerCase().includes(this.searchTerm.toLowerCase()) ||
        u.email.toLowerCase().includes(this.searchTerm.toLowerCase())
      );
    });
  }

  // ── Universal File Upload Handler with Instant Preview ────
  onFileUpload(event: Event, folder: 'destinations' | 'hero' | 'gallery' | 'documents'): void {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) return;

    const file = input.files[0];
    this.uploading = true;
    this.uploadStatus[folder] = 'uploading';
    this.uploadProgressName = file.name;

    // 1. Instant local base64 preview for zero-delay visual feedback
    if (file.type.startsWith('image/')) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const previewData = e.target?.result as string;
        if (folder === 'destinations') this.destPreview = previewData;
        else if (folder === 'hero') this.bannerPreview = previewData;
        else if (folder === 'gallery') this.galleryPreview = previewData;
      };
      reader.readAsDataURL(file);
    }

    // 2. Upload to server
    this.api.uploadFile(file, folder).subscribe({
      next: (res) => {
        this.uploading = false;
        if (res.status === 1 && res.url) {
          if (folder === 'destinations') this.destForm.imageUrl = res.url;
          else if (folder === 'hero') this.bannerForm.imageUrl = res.url;
          else if (folder === 'gallery') this.galleryForm.url = res.url;
          else if (folder === 'documents') {
            this.docForm.fileUrl = res.url;
            this.docForm.fileName = res.fileName || file.name;
            this.docForm.fileSizeKb = res.fileSizeKb || Math.round(file.size / 1024);
          }
          this.uploadStatus[folder] = 'success';
          this.showToast(`Uploaded "${file.name}" successfully! Click Save to apply changes.`, 'success');
        } else {
          this.uploadStatus[folder] = 'error';
          this.showToast(res.message || 'Upload failed', 'error');
        }
      },
      error: (err) => {
        this.uploading = false;
        this.uploadStatus[folder] = 'error';
        this.showToast(err.error?.message || 'Error uploading file', 'error');
      }
    });
  }

  selectSampleImage(folder: 'destinations' | 'hero' | 'gallery', url: string): void {
    if (folder === 'destinations') {
      this.destPreview = null;
      this.destForm.imageUrl = url;
    } else if (folder === 'hero') {
      this.bannerPreview = null;
      this.bannerForm.imageUrl = url;
    } else if (folder === 'gallery') {
      this.galleryPreview = null;
      this.galleryForm.url = url;
    }
    this.uploadStatus[folder] = 'success';
    this.showToast('Selected image from travel library. Click Save to apply.', 'success');
  }

  onImageError(event: Event): void {
    const img = event.target as HTMLImageElement;
    if (!img.src.includes('taj-mahal.jpg')) {
      img.src = 'assets/images/destinations/taj-mahal.jpg';
    }
  }

  // ── Modal Open / Close ──────────────────────────────────
  openCreateModal(tab: AdminTab): void {
    this.modalMode = 'create';
    this.activeModal = tab;
    this.modalOpen = true;
    this.destPreview = null;
    this.bannerPreview = null;
    this.galleryPreview = null;
    this.uploadStatus = {};

    if (tab === 'destinations') {
      this.destForm = {
        name: '',
        era: '',
        yearLabel: '',
        location: '',
        category: 'heritage',
        priceInr: undefined,
        durationDays: 4,
        difficulty: 'Moderate',
        imageEmoji: '',
        imageUrl: '',
        highlights: [],
        shortDescription: '',
        description: '',
        isFeatured: false,
        slug: '',
        regionId: null,
        tourType: 'domestic',
        availability: 'available',
        isActive: true,
        priceNote: 'per person',
        inclusions: [],
        exclusions: [],
        metaTitle: '',
        metaDescription: ''
      };
    } else if (tab === 'documents') {
      this.docForm = {
        title: '',
        documentType: 'Tour Voucher',
        description: '',
        fileUrl: '',
        fileName: '',
        fileSizeKb: 0,
        isActive: true
      };
    } else if (tab === 'users') {
      this.userForm = {
        fullName: '',
        email: '',
        phone: '',
        isAdmin: true,
        role: 'sales',
        password: ''
      };
    } else if (tab === 'banners') {
      this.bannerForm = {
        badgeText: 'SACRED EXPEDITION',
        title: '',
        titleHighlight: '',
        subtitle: '',
        imageUrl: 'assets/images/hero/kedarnath.jpg',
        ctaText: 'Explore Package',
        ctaLink: '/destinations',
        displayOrder: this.banners.length + 1,
        isActive: true
      };
    } else if (tab === 'categories') {
      this.categoryForm = {
        name: '',
        slug: '',
        icon: '🧭',
        description: '',
        displayOrder: this.categories.length + 1,
        isActive: true
      };
    } else if (tab === 'gallery') {
      this.galleryForm = {
        label: '',
        url: 'assets/images/gallery/taj-mahal.jpg',
        location: 'India',
        displayOrder: this.gallery.length + 1
      };
    } else if (tab === 'call-entry') {
      this.callForm = {
        callerName: '',
        phone: '',
        email: '',
        city: '',
        callType: 'Inbound',
        callStatus: 'New Lead',
        paxCount: 2,
        travelDatePreference: '',
        budget: undefined,
        destinationId: this.destinations.length ? this.destinations[0].id : undefined,
        destinationName: this.destinations.length ? this.destinations[0].name : '',
        assignedTo: this.currentAdmin?.fullName || 'Sales Desk',
        notes: ''
      };
    } else if (tab === 'quotation') {
      const defaultDest = this.destinations.length ? this.destinations[0] : null;
      this.quoteForm = {
        customerName: '',
        customerPhone: '',
        customerEmail: '',
        customerCity: '',
        destinationId: defaultDest?.id,
        packageName: defaultDest ? defaultDest.name : 'Sacred Himalayan Yatra',
        durationDays: defaultDest?.durationDays || 5,
        paxCount: 2,
        hotelCategory: 'Deluxe (3-Star)',
        transportType: 'AC Innova / SUV',
        basePricePerPerson: defaultDest?.priceInr || 15000,
        totalBaseAmount: (defaultDest?.priceInr || 15000) * 2,
        discountAmount: 0,
        taxPercent: 5,
        taxAmount: Math.round(((defaultDest?.priceInr || 15000) * 2 * 0.05) * 100) / 100,
        grandTotal: Math.round(((defaultDest?.priceInr || 15000) * 2 * 1.05) * 100) / 100,
        status: 'Draft',
        inclusions: 'Hotel accommodation with daily breakfast\nPrivate AC Vehicle for all transfers & sightseeing\nTemple VIP Darshan assistance\nExperienced Tour Escort',
        exclusions: 'Airfare / Train tickets\nPersonal expenses, laundry, telephone\nLunch & Dinner unless specified\nEntry fees to monuments',
        termsConditions: '50% advance payment required to confirm reservation.\nQuotation valid for 7 calendar days from issuance.\nStandard cancellation terms apply.',
        createdBy: this.currentAdmin?.fullName || 'KaalYatri Desk'
      };
    }
  }

  openEditModal(tab: AdminTab, item: any): void {
    this.modalMode = 'edit';
    this.activeModal = tab;
    this.modalOpen = true;
    this.destPreview = null;
    this.bannerPreview = null;
    this.galleryPreview = null;
    this.uploadStatus = {};

    if (tab === 'destinations') {
      this.destForm = { ...item };
    } else if (tab === 'documents') {
      this.docForm = { ...item };
    } else if (tab === 'users') {
      this.userForm = { ...item, password: '' };
    } else if (tab === 'banners') {
      this.bannerForm = { ...item };
    } else if (tab === 'categories') {
      this.categoryForm = { ...item };
    } else if (tab === 'gallery') {
      this.galleryForm = { ...item };
    } else if (tab === 'call-entry') {
      this.callForm = { ...item };
    } else if (tab === 'quotation') {
      this.quoteForm = { ...item };
    }
  }

  closeModal(): void {
    this.modalOpen = false;
    this.activeModal = null;
  }

  // ── Save Form Handlers ──────────────────────────────────
  saveDestination(): void {
    if (!this.destForm.name) {
      this.showToast('Please enter a tour name', 'error');
      return;
    }
    if (!this.destForm.priceInr || !this.destForm.durationDays) {
      this.showToast('Please enter a price and a duration', 'error');
      return;
    }
    const id = this.modalMode === 'edit' ? this.destForm.id : undefined;
    this.api.saveDestination(this.destForm, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Destination saved', 'success');
        this.closeModal();
        this.loadDestinations();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  saveDocument(): void {
    if (!this.docForm.title || !this.docForm.fileUrl) {
      this.showToast('Document title and file are required', 'error');
      return;
    }
    const id = this.modalMode === 'edit' ? this.docForm.id : undefined;
    this.api.saveDocument(this.docForm, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Document saved', 'success');
        this.closeModal();
        this.loadDocuments();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  saveUser(): void {
    if (!this.userForm.email || !this.userForm.fullName) {
      this.showToast('Name and email are required', 'error');
      return;
    }
    if (this.modalMode === 'create' && !this.userForm.password) {
      this.showToast('Password is required for new user', 'error');
      return;
    }
    const id = this.modalMode === 'edit' ? this.userForm.id : undefined;
    this.api.saveUser(this.userForm, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'User saved', 'success');
        this.closeModal();
        this.loadUsers();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  saveBanner(): void {
    if (!this.bannerForm.title || !this.bannerForm.imageUrl) {
      this.showToast('Title and banner image are required', 'error');
      return;
    }
    const id = this.modalMode === 'edit' ? this.bannerForm.id : undefined;
    this.api.saveBanner(this.bannerForm, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Banner saved', 'success');
        this.closeModal();
        this.loadBanners();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  saveCategory(): void {
    if (!this.categoryForm.name) {
      this.showToast('Category name is required', 'error');
      return;
    }
    const id = this.modalMode === 'edit' ? this.categoryForm.id : undefined;
    this.api.saveCategory(this.categoryForm, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Category saved', 'success');
        this.closeModal();
        this.loadCategories();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  saveGalleryItem(): void {
    if (!this.galleryForm.label || !this.galleryForm.url) {
      this.showToast('Label and image URL are required', 'error');
      return;
    }
    const id = this.modalMode === 'edit' ? this.galleryForm.id : undefined;
    this.api.saveGallery(this.galleryForm, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Gallery item saved', 'success');
        this.closeModal();
        this.loadGallery();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  // ── Delete Handlers ─────────────────────────────────────
  confirmDelete(type: string, id: number, name: string): void {
    this.deleteTarget = { type, id, name };
    this.deleteConfirmOpen = true;
  }

  closeDeleteModal(): void {
    this.deleteConfirmOpen = false;
    this.deleteTarget = null;
  }

  executeDelete(): void {
    if (!this.deleteTarget) return;

    const { type, id } = this.deleteTarget;
    let req: any;

    if (type === 'destination') req = this.api.deleteDestination(id);
    else if (type === 'document') req = this.api.deleteDocument(id);
    else if (type === 'user') req = this.api.deleteUser(id);
    else if (type === 'banner') req = this.api.deleteBanner(id);
    else if (type === 'category') req = this.api.deleteCategory(id);
    else if (type === 'gallery') req = this.api.deleteGallery(id);
    else if (type === 'call') req = this.api.deleteCall(id);
    else if (type === 'quotation') req = this.api.deleteQuotation(id);
    else if (type === 'itinerary_day') req = this.api.deleteItineraryDay(id);
    else if (type === 'spot') req = this.api.deleteSpot(id);

    if (req) {
      req.subscribe({
        next: (res: any) => {
          this.showToast(res.message || 'Item deleted successfully', 'success');
          this.closeDeleteModal();
          if (type === 'itinerary_day' || type === 'spot') {
            this.loadItineraries();
            this.loadSpots();
          } else {
            this.loadAllMasters();
            this.loadStats();
          }
        },
        error: (err: any) => {
          this.showToast(err.error?.message || 'Delete failed', 'error');
        }
      });
    }
  }

  // ── Call Entry Handlers ──────────────────────────────────
  saveCall(): void {
    if (!this.callForm.callerName || !this.callForm.phone) {
      this.showToast('Caller name and phone number are required', 'error');
      return;
    }

    if (this.callForm.destinationId) {
      const d = this.destinations.find(dest => dest.id === Number(this.callForm.destinationId));
      if (d) this.callForm.destinationName = d.name;
    }

    const obs = this.modalMode === 'edit' && this.callForm.id
      ? this.api.updateCall(this.callForm.id, this.callForm)
      : this.api.createCall(this.callForm);

    obs.subscribe({
      next: (res) => {
        this.showToast(res.message || 'Call entry saved successfully', 'success');
        this.closeModal();
        this.loadCalls();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  updateCallStatus(call: CallEntry, event: Event): void {
    const select = event.target as HTMLSelectElement;
    const newStatus = select.value;
    this.api.patchCallStatus(call.id, newStatus).subscribe({
      next: (res) => {
        call.callStatus = newStatus;
        this.showToast(res.message || `Status updated to ${newStatus}`, 'success');
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Status update failed', 'error')
    });
  }

  openQuoteFromCall(call: CallEntry): void {
    let dest = this.destinations.find(d => d.id === call.destinationId);
    if (!dest && this.destinations.length) dest = this.destinations[0];

    this.modalMode = 'create';
    this.activeModal = 'quotation';
    this.modalOpen = true;

    const baseRate = dest?.priceInr || 15000;
    const pax = call.paxCount || 2;
    const totalBase = baseRate * pax;
    const taxAmt = Math.round(totalBase * 0.05 * 100) / 100;

    this.quoteForm = {
      callEntryId: call.id,
      customerName: call.callerName,
      customerPhone: call.phone,
      customerEmail: call.email || '',
      customerCity: call.city || '',
      destinationId: dest?.id,
      packageName: dest?.name || call.destinationName || 'Sacred Pilgrimage Package',
      durationDays: dest?.durationDays || 5,
      travelDate: call.travelDatePreference ? call.travelDatePreference.slice(0, 10) : '',
      paxCount: pax,
      hotelCategory: 'Deluxe (3-Star)',
      transportType: 'AC Innova / SUV',
      basePricePerPerson: baseRate,
      totalBaseAmount: totalBase,
      discountAmount: 0,
      taxPercent: 5,
      taxAmount: taxAmt,
      grandTotal: totalBase + taxAmt,
      status: 'Draft',
      inclusions: 'Hotel accommodation with daily breakfast\nPrivate AC Vehicle for all transfers & sightseeing\nTemple VIP Darshan assistance\nExperienced Tour Escort',
      exclusions: 'Airfare / Train tickets\nPersonal expenses, laundry, telephone\nLunch & Dinner unless specified\nEntry fees to monuments',
      termsConditions: '50% advance payment required to confirm reservation.\nQuotation valid for 7 calendar days from issuance.\nStandard cancellation terms apply.',
      createdBy: this.currentAdmin?.fullName || 'KaalYatri Desk'
    };
  }

  // ── Quotation Handlers & Financial Calculator ────────────
  onQuoteDestinationChange(): void {
    const destId = Number(this.quoteForm.destinationId);
    const dest = this.destinations.find(d => d.id === destId);
    if (dest) {
      this.quoteForm.packageName = dest.name;
      this.quoteForm.durationDays = dest.durationDays || 5;
      if (dest.priceInr) {
        this.quoteForm.basePricePerPerson = dest.priceInr;
        this.calculateQuoteFinancials();
      }
    }
  }

  calculateQuoteFinancials(): void {
    const pax = Number(this.quoteForm.paxCount) || 1;
    const base = Number(this.quoteForm.basePricePerPerson) || 0;
    const discount = Number(this.quoteForm.discountAmount) || 0;
    const taxPct = Number(this.quoteForm.taxPercent) || 0;

    const totalBase = Math.round(pax * base * 100) / 100;
    const taxable = Math.max(0, totalBase - discount);
    const taxAmt = Math.round(((taxable * taxPct) / 100) * 100) / 100;
    const grand = Math.round((taxable + taxAmt) * 100) / 100;

    this.quoteForm.totalBaseAmount = totalBase;
    this.quoteForm.taxAmount = taxAmt;
    this.quoteForm.grandTotal = grand;
  }

  saveQuotation(): void {
    if (!this.quoteForm.customerName || !this.quoteForm.customerPhone || !this.quoteForm.packageName) {
      this.showToast('Customer name, phone, and package name are required', 'error');
      return;
    }

    this.calculateQuoteFinancials();

    const obs = this.modalMode === 'edit' && this.quoteForm.id
      ? this.api.updateQuotation(this.quoteForm.id, this.quoteForm)
      : this.api.createQuotation(this.quoteForm);

    obs.subscribe({
      next: (res) => {
        this.showToast(res.message || 'Quotation saved successfully', 'success');
        this.closeModal();
        this.loadQuotations();
        this.loadCalls();
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Save failed', 'error')
    });
  }

  updateQuoteStatus(quote: Quotation, event: Event): void {
    const select = event.target as HTMLSelectElement;
    const newStatus = select.value;
    this.api.patchQuotationStatus(quote.id, newStatus).subscribe({
      next: (res) => {
        quote.status = newStatus;
        this.showToast(res.message || `Status updated to ${newStatus}`, 'success');
        this.loadStats();
      },
      error: (err) => this.showToast(err.error?.message || 'Status update failed', 'error')
    });
  }

  openQuotePreview(quote: Quotation): void {
    this.selectedQuotation = quote;
    this.quotePreviewModalOpen = true;
  }

  closeQuotePreview(): void {
    this.quotePreviewModalOpen = false;
    this.selectedQuotation = null;
  }

  printProposal(): void {
    window.print();
  }

  convertQuoteToBooking(quote: Quotation): void {
    if (!confirm(`Are you sure you want to convert Quotation ${quote.quotationNo} for ${quote.customerName} into an official confirmed Booking?`)) {
      return;
    }

    this.api.convertQuotationToBooking(quote.id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Quotation converted to booking!', 'success');
        quote.status = 'Converted to Booking';
        this.loadBookings();
        this.loadQuotations();
        this.loadStats();
        if (this.quotePreviewModalOpen) {
          this.closeQuotePreview();
        }
      },
      error: (err) => this.showToast(err.error?.message || 'Conversion failed', 'error')
    });
  }

  // ── Payments and refunds ─────────────────────────────────
  get isMainAdmin(): boolean {
    return this.currentAdmin?.role === 'admin';
  }

  loadPayments(): void {
    this.paymentsLoading = true;
    this.api.getPayments(this.paymentFilter === 'all' ? undefined : this.paymentFilter).subscribe({
      next: (res) => {
        this.paymentsLoading = false;
        this.payments = res.data || [];
      },
      error: () => {
        this.paymentsLoading = false;
        this.showToast('Could not load payments. Please refresh the page.', 'error');
      },
    });
  }

  setPaymentFilter(value: string): void {
    this.paymentFilter = value;
    this.loadPayments();
  }

  paymentLabel(status: string): string {
    return { created: 'Not completed', paid: 'Paid', failed: 'Failed', refunded: 'Refunded' }[status] || status;
  }

  refundableAmount(payment: PaymentRecord): number {
    return Number((payment.amount - (payment.refundedAmount || 0)).toFixed(2));
  }

  startRefund(payment: PaymentRecord): void {
    this.refundingId = payment.id;
    this.refundAmount = this.refundableAmount(payment);
  }

  cancelRefund(): void {
    this.refundingId = null;
  }

  confirmRefund(payment: PaymentRecord): void {
    const refundable = this.refundableAmount(payment);
    if (!(this.refundAmount > 0) || this.refundAmount > refundable) {
      this.showToast(`Enter an amount above 0 and up to ${refundable.toFixed(2)}.`, 'error');
      return;
    }
    this.refunding = true;
    this.api.refundPayment(payment.id, this.refundAmount).subscribe({
      next: (res) => {
        this.refunding = false;
        this.refundingId = null;
        this.showToast(res.message || 'Refund started.', 'success');
        this.loadPayments();
        this.loadBookings();
      },
      error: (err) => {
        this.refunding = false;
        this.showToast(err?.error?.error || err?.error?.message || 'The refund could not be started.', 'error');
      },
    });
  }

  // ── Booking Status Update ────────────────────────────────
  updateBookingStatus(booking: BookingRecord, event: Event): void {
    const select = event.target as HTMLSelectElement;
    const newStatus = select.value;
    this.api.updateBookingStatus(booking.id, newStatus).subscribe({
      next: (res) => {
        booking.status = newStatus;
        this.showToast(res.message || 'Booking status updated', 'success');
      },
      error: (err) => this.showToast(err.error?.message || 'Update failed', 'error')
    });
  }

  // ── Page Masters Save Handlers ──────────────────────────
  saveHeaderSettings(): void {
    this.savingSettings = true;
    this.api.updateSiteSetting('header', this.headerSettings).subscribe({
      next: () => {
        this.savingSettings = false;
        this.showToast('Header master saved successfully! Changes are live.', 'success');
      },
      error: (err) => {
        this.savingSettings = false;
        this.showToast(err.error?.message || 'Failed to save header settings', 'error');
      }
    });
  }

  saveFooterSettings(): void {
    this.savingSettings = true;
    this.api.updateSiteSetting('footer', this.footerSettings).subscribe({
      next: () => {
        this.savingSettings = false;
        this.showToast('Footer master saved successfully! Changes are live.', 'success');
      },
      error: (err) => {
        this.savingSettings = false;
        this.showToast(err.error?.message || 'Failed to save footer settings', 'error');
      }
    });
  }

  saveAboutSettings(): void {
    this.savingSettings = true;
    this.api.updateSiteSetting('about', this.aboutSettings).subscribe({
      next: () => {
        this.savingSettings = false;
        this.showToast('About Us page content saved successfully!', 'success');
      },
      error: (err) => {
        this.savingSettings = false;
        this.showToast(err.error?.message || 'Failed to save about settings', 'error');
      }
    });
  }

  saveContactSettings(): void {
    this.savingSettings = true;
    this.api.updateSiteSetting('contact', this.contactSettings).subscribe({
      next: () => {
        this.savingSettings = false;
        this.showToast('Contact Us page details saved successfully!', 'success');
      },
      error: (err) => {
        this.savingSettings = false;
        this.showToast(err.error?.message || 'Failed to save contact settings', 'error');
      }
    });
  }

  // ── Team Member Helpers ──────────────────────────────────
  addTeamMember(): void {
    if (!this.aboutSettings.teamMembers) {
      this.aboutSettings.teamMembers = [];
    }
    this.aboutSettings.teamMembers.push({
      name: '',
      role: '',
      phone: '',
      emoji: '👤'
    });
  }

  removeTeamMember(index: number): void {
    if (this.aboutSettings.teamMembers) {
      this.aboutSettings.teamMembers.splice(index, 1);
    }
  }

  // ── Logo Upload Handler ──────────────────────────────────
  onLogoUpload(event: Event, target: 'header' | 'footer'): void {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) return;

    const file = input.files[0];
    this.uploading = true;
    this.uploadStatus[target] = 'uploading';
    this.uploadProgressName = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
      const dataUrl = e.target?.result as string;
      if (target === 'header') this.headerLogoPreview = dataUrl;
      else if (target === 'footer') this.footerLogoPreview = dataUrl;
    };
    reader.readAsDataURL(file);

    this.api.uploadFile(file, 'hero').subscribe({
      next: (res) => {
        this.uploading = false;
        if (res.status === 1 && res.url) {
          if (target === 'header') this.headerSettings.logoUrl = res.url;
          else if (target === 'footer') this.footerSettings.logoUrl = res.url;
          this.uploadStatus[target] = 'success';
          this.showToast(`Logo "${file.name}" uploaded! Click Save to apply.`, 'success');
        } else {
          this.uploadStatus[target] = 'error';
          this.showToast(res.message || 'Upload failed', 'error');
        }
      },
      error: (err) => {
        this.uploading = false;
        this.uploadStatus[target] = 'error';
        this.showToast(err.error?.message || 'Upload failed', 'error');
      }
    });
  }

  // ── Itinerary & Spot Master Handlers ────────────────────────────
  selectItinDestination(destId: number | 'all'): void {
    this.selectedItinDestinationId = destId;
    if (destId === 'all') {
      this.selectedItinDestination = null;
    } else {
      this.selectedItinDestination = this.destinations.find(d => d.id === Number(destId)) || null;
    }
    this.loadItineraries(destId);
    this.loadSpots(destId);
  }

  onItinDestinationChange(val: any): void {
    if (val === 'all') {
      this.selectItinDestination('all');
    } else {
      const id = Number(val);
      if (id) {
        this.selectItinDestination(id);
      }
    }
  }

  loadItineraries(destId?: number | 'all'): void {
    const targetId = destId !== undefined ? destId : this.selectedItinDestinationId;
    this.loadingItineraries = true;
    this.api.getAdminItineraries(targetId).subscribe({
      next: (res) => {
        this.loadingItineraries = false;
        const list = (res.data || []).map(day => ({
          ...day,
          expanded: true
        }));
        if (!targetId || targetId === 'all') {
          this.allItineraries = list;
        }
        this.itineraries = list;
      },
      error: (err) => {
        this.loadingItineraries = false;
        this.showToast(err.error?.message || 'Failed to load itineraries', 'error');
      }
    });
  }

  loadSpots(destId?: number | 'all'): void {
    const targetId = destId !== undefined ? destId : this.selectedItinDestinationId;
    this.loadingSpots = true;
    this.api.getAdminSpots(targetId).subscribe({
      next: (res) => {
        this.loadingSpots = false;
        const list = res.data || [];
        if (!targetId || targetId === 'all') {
          this.allSpots = list;
        }
        this.spots = list;
      },
      error: (err) => {
        this.loadingSpots = false;
        this.showToast(err.error?.message || 'Failed to load spots', 'error');
      }
    });
  }

  openItinModal(mode: 'create' | 'edit', day?: TourItinerary): void {
    this.itinModalMode = mode;
    this.itinDayPreview = null;
    this.itinModalOpen = true;

    if (mode === 'create') {
      const targetDestId = (this.selectedItinDestinationId && this.selectedItinDestinationId !== 'all')
        ? Number(this.selectedItinDestinationId)
        : (this.destinations.length ? this.destinations[0].id : undefined);

      const daysForTarget = this.allItineraries.filter(d => (d.destinationId || d.destination_id) === targetDestId);
      const nextDayNum = daysForTarget.length + 1;

      this.itinForm = {
        destinationId: targetDestId,
        dayNumber: nextDayNum,
        title: '',
        activityType: 'Darshan & Sightseeing',
        timing: '08:00 AM – 06:00 PM',
        meals: 'Breakfast & Dinner',
        stay: 'Standard Deluxe Hotel',
        imageUrl: '',
        description: ''
      };
    } else if (day) {
      this.itinForm = {
        ...day,
        destinationId: day.destinationId || day.destination_id,
        dayNumber: day.dayNumber !== undefined ? day.dayNumber : day.day_number,
        activityType: day.activityType || day.activity_type,
        imageUrl: day.imageUrl || day.image_url
      };
      if (this.itinForm.imageUrl) {
        this.itinDayPreview = this.itinForm.imageUrl;
      }
    }
  }

  closeItinModal(): void {
    this.itinModalOpen = false;
    this.itinDayPreview = null;
  }

  saveItineraryDay(): void {
    const dayNum = Number(this.itinForm.dayNumber);
    const destId = this.itinForm.destinationId || (this.selectedItinDestinationId !== 'all' ? this.selectedItinDestinationId : null);

    if (!this.itinForm.title || !dayNum) {
      this.showToast('Please provide Day Number and Title', 'error');
      return;
    }
    if (!destId) {
      this.showToast('Please select a Destination Package for this day', 'error');
      return;
    }

    const payload: Partial<TourItinerary> = {
      ...this.itinForm,
      destinationId: Number(destId),
      dayNumber: dayNum
    };
    const id = this.itinModalMode === 'edit' ? this.itinForm.id : undefined;

    this.api.saveItineraryDay(payload, id).subscribe({
      next: (res) => {
        this.showToast(res.message || 'Itinerary day saved successfully', 'success');
        this.closeItinModal();
        this.loadItineraries();
        this.loadSpots();
      },
      error: (err) => this.showToast(err.error?.message || 'Failed to save itinerary day', 'error')
    });
  }

  openSpotModal(mode: 'create' | 'edit', day?: TourItinerary | null, spot?: ItinerarySpot): void {
    this.spotModalMode = mode;
    this.spotPhotoPreview = null;
    this.spotModalOpen = true;

    if (day) {
      this.selectedDayForSpot = day;
      this.spotModalDestId = day.destinationId || day.destination_id || null;
      this.spotModalItinId = day.id || null;
    } else {
      this.selectedDayForSpot = null;
      if (this.selectedItinDestinationId && this.selectedItinDestinationId !== 'all') {
        this.spotModalDestId = Number(this.selectedItinDestinationId);
      } else if (this.destinations.length) {
        this.spotModalDestId = this.destinations[0].id;
      }
      const daysForDest = this.availableDaysForSpotModal;
      this.spotModalItinId = daysForDest.length ? daysForDest[0].id! : null;
    }

    if (mode === 'create') {
      this.spotForm = {
        name: '',
        activityTag: 'Sightseeing',
        bestTime: 'Morning',
        imageUrl: '',
        description: '',
        displayOrder: day ? ((day.spots?.length || 0) + 1) : 1
      };
    } else if (spot) {
      this.spotForm = {
        ...spot,
        activityTag: spot.activityTag || spot.activity_tag,
        bestTime: spot.bestTime || spot.best_time,
        imageUrl: spot.imageUrl || spot.image_url,
        displayOrder: spot.displayOrder !== undefined ? spot.displayOrder : spot.display_order
      };
      if (spot.destinationId) this.spotModalDestId = spot.destinationId;
      if (spot.itineraryId) this.spotModalItinId = spot.itineraryId;
      if (this.spotForm.imageUrl) {
        this.spotPhotoPreview = this.spotForm.imageUrl;
      }
    }
  }

  onSpotModalDestChange(destIdVal: any): void {
    this.spotModalDestId = Number(destIdVal);
    const days = this.availableDaysForSpotModal;
    this.spotModalItinId = days.length ? days[0].id! : null;
  }

  closeSpotModal(): void {
    this.spotModalOpen = false;
    this.selectedDayForSpot = null;
    this.spotPhotoPreview = null;
  }

  saveSpot(): void {
    if (!this.spotForm.name) {
      this.showToast('Please provide a spot name', 'error');
      return;
    }

    const targetItinId = this.selectedDayForSpot?.id || this.spotModalItinId || this.spotForm.itineraryId;
    if (!targetItinId) {
      this.showToast('Please select an Itinerary Day for this spot', 'error');
      return;
    }

    if (this.spotModalMode === 'create') {
      this.api.addSpotToDay(targetItinId, this.spotForm).subscribe({
        next: (res) => {
          this.showToast(res.message || `Spot "${this.spotForm.name}" added successfully`, 'success');
          this.closeSpotModal();
          this.loadItineraries();
          this.loadSpots();
        },
        error: (err) => this.showToast(err.error?.message || 'Failed to add spot', 'error')
      });
    } else if (this.spotForm.id) {
      this.api.updateSpot(this.spotForm.id, this.spotForm).subscribe({
        next: (res) => {
          this.showToast(res.message || `Spot "${this.spotForm.name}" updated`, 'success');
          this.closeSpotModal();
          this.loadItineraries();
          this.loadSpots();
        },
        error: (err) => this.showToast(err.error?.message || 'Failed to update spot', 'error')
      });
    }
  }

  onItinPhotoUpload(event: Event, target: 'day' | 'spot'): void {
    const input = event.target as HTMLInputElement;
    if (!input.files || input.files.length === 0) return;

    const file = input.files[0];
    this.uploading = true;
    this.uploadProgressName = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
      const dataUrl = e.target?.result as string;
      if (target === 'day') this.itinDayPreview = dataUrl;
      else this.spotPhotoPreview = dataUrl;
    };
    reader.readAsDataURL(file);

    this.api.uploadFile(file, target === 'day' ? 'itineraries' : 'spots').subscribe({
      next: (res) => {
        this.uploading = false;
        if (res.status === 1 && res.url) {
          if (target === 'day') this.itinForm.imageUrl = res.url;
          else this.spotForm.imageUrl = res.url;
          this.showToast(`Uploaded "${file.name}" successfully!`, 'success');
        } else {
          this.showToast(res.message || 'Upload failed', 'error');
        }
      },
      error: (err) => {
        this.uploading = false;
        this.showToast(err.error?.message || 'Upload error', 'error');
      }
    });
  }

  toggleDayExpanded(day: TourItinerary): void {
    day.expanded = !day.expanded;
  }
}
