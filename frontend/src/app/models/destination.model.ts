export interface Destination {
  id: number;
  name: string;
  era: string;
  yearLabel: string;
  shortDescription: string;
  description: string;
  priceInr: number;
  durationDays: number;
  difficulty: string;
  imageEmoji: string;
  accentColor: string;
  highlights: string[];
  isFeatured: boolean;
  imageUrl?: string;
  location?: string;
  category?: string;
  rating?: number;
  duration?: any;
  price?: any;
  itineraryCount?: number;
  spotCount?: number;
  slug?: string;
  regionId?: number | null;
  regionName?: string | null;
  regionSlug?: string | null;
  tourType?: string;
  availability?: string;
  isActive?: boolean;
  priceNote?: string | null;
  inclusions?: string[];
  exclusions?: string[];
  metaTitle?: string | null;
  metaDescription?: string | null;
  reviewCount?: number;
  reviewAverage?: number | null;
}

/** The compact shape returned by listing endpoints. */
export interface TourCard {
  id: number;
  slug: string;
  name: string;
  shortDescription: string;
  priceInr: number;
  priceNote?: string | null;
  durationDays: number;
  difficulty?: string;
  imageUrl?: string | null;
  location?: string;
  category?: string;
  regionId?: number | null;
  regionName?: string | null;
  regionSlug?: string | null;
  tourType?: string;
  availability?: string;
  isFeatured?: boolean;
  reviewCount?: number;
  reviewAverage?: number | null;
  itineraryCount?: number;
  previewImages?: string[];
  imageCredit?: string | null;
  imageSourceUrl?: string | null;
}

export interface Departure {
  id: number;
  destinationId: number;
  destinationName?: string | null;
  startDate: string;
  endDate?: string | null;
  priceInr?: number | null;
  seatsTotal?: number | null;
  seatsConfirmed?: number;
  seatsLeft?: number | null;
  status: string;
  isBookable: boolean;
  notes?: string | null;
}

export interface TourDetail extends TourCard {
  description: string;
  highlights: string[];
  inclusions: string[];
  exclusions: string[];
  metaTitle?: string | null;
  metaDescription?: string | null;
  itineraries: TourItinerary[];
  gallery: { url: string; caption?: string | null; credit?: string | null; sourceUrl?: string | null }[];
  departures: Departure[];
  documents: { id: number; title: string; documentType: string; fileUrl: string; fileSizeKb: number }[];
  reviews: Review[];
  related: TourCard[];
}

export interface RegionSummary {
  id: number;
  slug: string;
  name: string;
  tourType: string;
  country: string;
  tagline?: string | null;
  description?: string | null;
  imageUrl?: string | null;
  bestTime?: string | null;
  idealDuration?: string | null;
  highlights: string[];
  travelInfo?: string | null;
  isFeatured: boolean;
  isActive?: boolean;
  displayOrder?: number;
  metaTitle?: string | null;
  metaDescription?: string | null;
  packageCount: number;
  startingPrice?: number | null;
  imageCredit?: string | null;
  imageSourceUrl?: string | null;
}

export interface RegionDetail extends RegionSummary {
  packages: TourCard[];
}

export interface HowStep {
  title: string;
  text: string;
}

export interface HomepageContent {
  heroEyebrow?: string;
  heroTitle?: string;
  heroSubtitle?: string;
  searchPlaceholder?: string;
  destinationsEyebrow?: string;
  destinationsTitle?: string;
  destinationsSubtitle?: string;
  packagesEyebrow?: string;
  packagesTitle?: string;
  packagesSubtitle?: string;
  whyEyebrow?: string;
  whyTitle?: string;
  howEyebrow?: string;
  howTitle?: string;
  howSteps?: HowStep[];
  testimonialsEyebrow?: string;
  testimonialsTitle?: string;
  galleryEyebrow?: string;
  galleryTitle?: string;
  faqEyebrow?: string;
  faqTitle?: string;
  enquiryEyebrow?: string;
  enquiryTitle?: string;
  enquirySubtitle?: string;
}

export interface SeoSettings {
  siteName?: string;
  defaultTitle?: string;
  defaultDescription?: string;
  ogImage?: string;
}

export interface PolicyPage {
  slug: string;
  title: string;
  content: string;
}

export interface SiteBootstrap {
  settings: {
    header: HeaderSettings;
    footer: FooterSettings;
    about: AboutSettings;
    contact: ContactSettings;
    homepage: HomepageContent;
    seo: SeoSettings;
    policies: { pages?: PolicyPage[] };
  };
  regions: { slug: string; name: string; tourType: string; packageCount: number }[];
  categories: TourCategory[];
  payments?: { enabled: boolean };
}

export interface HomeData {
  banners: HeroBanner[];
  featuredRegions: RegionSummary[];
  featuredPackages: TourCard[];
  domesticPackages: TourCard[];
  internationalPackages: TourCard[];
  categories: TourCategory[];
  features: PlatformFeature[];
  testimonials: TestimonialItem[];
  gallery: GalleryItem[];
  faqs: FaqItem[];
  stats: PlatformStats;
  content: HomepageContent;
}

export interface SearchResults {
  regions: { slug: string; name: string; packageCount: number }[];
  packages: TourCard[];
}

export interface BookingReceipt {
  reference: string;
  status: string;
  destinationName: string;
  travelDate: string;
  travelers: number;
}

export interface ContactPayload {
  name: string;
  email: string;
  phone?: string;
  subject?: string;
  message: string;
  enquiryType?: string;
  destinationId?: number | null;
  website?: string;
}

// Returned by the server when a payment order is created. The amount is in paise (1 rupee = 100).
export interface PaymentCheckout {
  reference: string;
  orderId: string;
  amount: number;
  currency: string;
  keyId: string;
  name: string;
  description: string;
  prefill: { name: string; email: string; contact: string };
  paymentStatus: string;
}

export interface BookingStatus {
  reference: string;
  status: string;
  paymentStatus: string;
  destinationName: string | null;
  travelDate: string | null;
  travelers: number;
  totalAmount: number | null;
  amountPaid: number;
  payments: {
    amount: number;
    currency: string;
    status: string;
    paymentId: string | null;
    failureReason: string | null;
    createdAt: string | null;
  }[];
}

export interface BookingPayload {
  destinationId: number;
  fullName: string;
  email: string;
  phone: string;
  adults: number;
  children: number;
  travelDate?: string | null;
  departureId?: number | null;
  notes?: string;
  website?: string;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone?: string;
  is_admin?: boolean;
}

export type StaffRole = 'admin' | 'editor' | 'sales';

export interface Review {
  id?: number;
  destination_id: number;
  user_id?: number;
  user_name?: string;
  rating: number;
  comment: string;
  created_date?: string;
  isApproved?: boolean;
  destinationName?: string | null;
}

export interface ReviewPayload {
  destination_id: number;
  rating: number;
  comment: string;
  user_name: string;
  website?: string;
}

export interface ItinerarySpot {
  id?: number;
  itinerary_id?: number;
  itineraryId?: number;
  day_number?: number;
  dayNumber?: number;
  day_title?: string;
  dayTitle?: string;
  destination_id?: number;
  destinationId?: number;
  destination_name?: string;
  destinationName?: string;
  name: string;
  description?: string;
  image_url?: string;
  imageUrl?: string;
  activity_tag?: string;
  activityTag?: string;
  best_time?: string;
  bestTime?: string;
  imageCredit?: string;
  imageSourceUrl?: string;
  display_order?: number;
  displayOrder?: number;
}

export interface TourItinerary {
  id?: number;
  destination_id: number;
  destinationId?: number;
  destinationName?: string;
  day_number: number;
  dayNumber?: number;
  title: string;
  description: string;
  activity_type?: string;
  activityType?: string;
  spots?: (ItinerarySpot | any)[];
  spot_names?: string[];
  spotNames?: string[];
  image_url?: string;
  imageUrl?: string;
  meals?: string;
  stay?: string;
  timing?: string;
  spotsCount?: number;
  expanded?: boolean;
}

export interface ApiResponse<T = any> {
  ok?: boolean;
  status?: number;
  message?: string;
  data?: T;
  error?: string;
  fields?: { [key: string]: string };
  access_token?: string;
  token_type?: string;
  user?: User;
}

export interface TourCategory {
  id: number;
  slug: string;
  name: string;
  icon: string;
  description?: string;
  displayOrder?: number;
  isActive?: boolean;
  count?: number;
}

export interface HeroBanner {
  id: number;
  badgeText: string;
  title: string;
  titleHighlight: string;
  subtitle: string;
  imageUrl: string;
  destinationId?: number | null;
  ctaText?: string;
  ctaLink?: string;
  displayOrder?: number;
  isActive?: boolean;
}

export interface PlatformFeature {
  id: number;
  title: string;
  text: string;
  iconType: string;
  displayOrder?: number;
  isActive?: boolean;
}

export interface TestimonialItem {
  id: number;
  name: string;
  city: string;
  quote: string;
  rating: number;
  tourName?: string;
  avatarUrl?: string;
  displayOrder?: number;
  isActive?: boolean;
}

export interface FaqItem {
  id: number;
  q: string;
  a: string;
  category?: string;
  displayOrder?: number;
  open?: boolean;
  isActive?: boolean;
}

export interface GalleryItem {
  id: number;
  label: string;
  url: string;
  location?: string;
  displayOrder?: number;
  isActive?: boolean;
}

export interface PlatformStats {
  packagesCount: number;
  destinationsCount: number;
  reviewsCount: number;
  averageRating: number | null;
}

export interface TravelDocument {
  id: number;
  title: string;
  documentType: string;
  description?: string;
  fileUrl: string;
  fileName: string;
  fileSizeKb: number;
  destinationId?: number | null;
  destinationName?: string | null;
  isActive: boolean;
  uploadedAt?: string;
}

export interface AdminUser {
  id: number;
  email: string;
  fullName: string;
  phone?: string;
  isAdmin: boolean;
  role?: StaffRole;
  createdAt?: string;
}

export interface PaymentRecord {
  id: number;
  booking_id: number;
  bookingReference: string;
  customerName: string;
  email: string;
  destinationName: string | null;
  travelDate: string | null;
  bookingPaymentStatus: string;
  amount: number;
  currency: string;
  status: string;
  transaction_id: string;
  payment_method: string;
  razorpayOrderId: string | null;
  razorpayPaymentId: string | null;
  verified: boolean;
  failureReason: string | null;
  refundId: string | null;
  refundedAmount: number;
  created_at: string | null;
  updated_at: string | null;
}

export interface BookingRecord {
  id: number;
  reference?: string;
  paymentStatus?: string;
  totalAmount?: number | null;
  amountPaid?: number;
  departureId?: number | null;
  adults?: number;
  children?: number;
  adminNotes?: string | null;
  destinationSlug?: string | null;
  destinationId: number;
  destinationName?: string;
  fullName: string;
  email: string;
  phone: string;
  travelers: number;
  travelDate: string;
  notes?: string;
  status: string;
  createdAt?: string;
}

export interface ContactRecord {
  id: number;
  name: string;
  email: string;
  phone?: string;
  subject?: string;
  message: string;
  createdAt?: string;
  created_at?: string;
  status?: string;
  enquiryType?: string;
  destinationId?: number | null;
  destinationName?: string | null;
  adminNotes?: string | null;
  isRead?: boolean;
}

export interface AdminStatsSummary {
  destinations: number;
  bookings: number;
  users: number;
  documents: number;
  banners: number;
  categories: number;
  gallery: number;
  reviews: number;
  subscribers: number;
  calls?: number;
  quotations?: number;
  regions?: number;
  newBookings?: number;
  newEnquiries?: number;
  pendingReviews?: number;
}

export interface CallEntry {
  id: number;
  callNumber: string;
  callerName: string;
  phone: string;
  email?: string | null;
  city?: string | null;
  destinationId?: number | null;
  destinationName?: string | null;
  callType: string;
  callStatus: string;
  callDate?: string | null;
  nextFollowupDate?: string | null;
  travelDatePreference?: string | null;
  paxCount: number;
  budget?: number | null;
  notes?: string | null;
  assignedTo?: string;
  createdAt?: string | null;
  updatedAt?: string | null;
}

export interface Quotation {
  id: number;
  quotationNo: string;
  callEntryId?: number | null;
  destinationId?: number | null;
  destinationName?: string | null;
  customerName: string;
  customerPhone: string;
  customerEmail?: string | null;
  customerCity?: string | null;
  packageName: string;
  durationDays: number;
  travelDate?: string | null;
  paxCount: number;
  hotelCategory: string;
  transportType: string;
  basePricePerPerson: number;
  totalBaseAmount: number;
  discountAmount: number;
  taxPercent: number;
  taxAmount: number;
  grandTotal: number;
  inclusions?: string | null;
  exclusions?: string | null;
  termsConditions?: string | null;
  validUntil?: string | null;
  status: string;
  createdBy?: string;
  createdAt?: string | null;
  updatedAt?: string | null;
}

// ── Page Masters & Site Settings Models ──────────────────────
export interface HeaderSettings {
  logoUrl?: string;
  brandPrefix?: string;
  brandAccent?: string;
  tagline?: string;
  ctaText?: string;
  ctaLink?: string;
  ctaButtonText?: string;
  ctaButtonLink?: string;
  supportPhone?: string;
  contactPhone?: string;
  announcement?: string;
  announcementText?: string;
  showAnnouncement?: boolean;
}

export interface FooterSocialLinks {
  instagram?: string;
  facebook?: string;
  twitter?: string;
  youtube?: string;
  linkedin?: string;
}

export interface FooterSettings {
  logoUrl?: string;
  brandPrefix?: string;
  brandAccent?: string;
  tagline?: string;
  description?: string;
  officeAddress?: string;
  contactEmail?: string;
  contactPhone?: string;
  copyrightText?: string;
  bottomNote?: string;
  socialLinks?: FooterSocialLinks;
  facebookUrl?: string;
  twitterUrl?: string;
  instagramUrl?: string;
  linkedinUrl?: string;
  youtubeUrl?: string;
}

export interface TeamMember {
  name: string;
  role: string;
  phone?: string;
  email?: string;
  emoji?: string;
  avatarUrl?: string;
  bio?: string;
}

export interface AboutSettings {
  heroEyebrow?: string;
  heroTitle?: string;
  heroSubtitle?: string;
  storyTitle?: string;
  storyHeading?: string;
  storyContent?: string;
  teamEyebrow?: string;
  teamTitle?: string;
  teamHeading?: string;
  teamMembers?: TeamMember[];
}

export interface ContactSettings {
  heroEyebrow?: string;
  heroTitle?: string;
  heroSubtitle?: string;
  officeTitle?: string;
  officeAddress?: string;
  emailTitle?: string;
  supportEmail?: string;
  phoneTitle?: string;
  phonePrimary?: string;
  directPhone?: string;
  phoneHours?: string;
  operatingHours?: string;
  helplineTitle?: string;
  emergencyTitle?: string;
  helplineNumber?: string;
  emergencyPhone?: string;
  helplineNote?: string;
  emergencyNote?: string;
  whatsappNumber?: string;
  whatsappLink?: string;
}

export interface AllSiteSettings {
  header: HeaderSettings;
  footer: FooterSettings;
  about: AboutSettings;
  contact: ContactSettings;
}

export interface ItineraryDay {
  day_number: number;
  title: string;
  description: string;
  meals?: string;
  stay?: string;
  activities?: string[];
}

export interface ParsedItinerary {
  status?: number;
  fileName: string;
  pageCount: number;
  title: string;
  subtitle: string;
  durationDays: number;
  durationNights: number;
  route: string;
  era: string;
  hotelCategory: string;
  vehicleType: string;
  priceEstimate: number;
  days: ItineraryDay[];
  inclusions: string[];
  exclusions: string[];
  highlights: string[];
  notes: string[];
  rawText: string;
  pages?: { pageNumber: number; text: string }[];
}


