import { CrudConfig } from '../admin-crud/admin-crud.component';
import { SettingsSection } from '../admin-settings-form/admin-settings-form.component';

type Option = { value: string | number | null; label: string };

const ACTIVE_FIELDS = [
  { key: 'displayOrder', label: 'Display order', type: 'number' as const, hint: 'Lower numbers appear first.', defaultValue: 0 },
  { key: 'isActive', label: 'Show on website', type: 'checkbox' as const, defaultValue: true },
];

export const REGIONS_CONFIG: CrudConfig = {
  resource: 'regions',
  singular: 'Destination',
  description: 'Places customers browse by, such as Rajasthan or Bali. Assign tour packages to a destination from the Tour Packages tab.',
  searchable: true,
  filters: [{ param: 'tourType', label: 'Type', options: [{ value: 'domestic', label: 'Domestic' }, { value: 'international', label: 'International' }] }],
  columns: [
    { key: 'imageUrl', label: 'Photo', kind: 'image' },
    { key: 'name', label: 'Name' },
    { key: 'tourType', label: 'Type', kind: 'status' },
    { key: 'packageCount', label: 'Tours' },
    { key: 'isFeatured', label: 'Featured', kind: 'bool' },
    { key: 'isActive', label: 'Visible', kind: 'bool' },
  ],
  fields: [
    { key: 'name', label: 'Name', type: 'text', required: true },
    { key: 'country', label: 'Country', type: 'text', defaultValue: 'India' },
    { key: 'tourType', label: 'Type', type: 'select', defaultValue: 'domestic', options: [{ value: 'domestic', label: 'Domestic' }, { value: 'international', label: 'International' }] },
    { key: 'slug', label: 'URL slug', type: 'text', hint: 'Leave blank to create it from the name.' },
    { key: 'tagline', label: 'Tagline', type: 'text', full: true },
    { key: 'description', label: 'Description', type: 'textarea' },
    { key: 'imageUrl', label: 'Cover photo', type: 'image', folder: 'regions' },
    { key: 'bestTime', label: 'Best time to visit', type: 'text' },
    { key: 'idealDuration', label: 'Ideal trip length', type: 'text' },
    { key: 'highlights', label: 'Highlights', type: 'list', hint: 'One per line.' },
    { key: 'travelInfo', label: 'Travel information', type: 'textarea', hint: 'How to get there, what to pack, permits and so on.' },
    { key: 'isFeatured', label: 'Feature on home page', type: 'checkbox' },
    ...ACTIVE_FIELDS,
    { key: 'metaTitle', label: 'SEO title', type: 'text', full: true },
    { key: 'metaDescription', label: 'SEO description', type: 'textarea' },
  ],
};

export function departuresConfig(tours: Option[]): CrudConfig {
  return {
    resource: 'departures',
    singular: 'Departure',
    description: 'Fixed dates for a tour. A tour with no dates here lets customers request any date. Seats are only counted once a booking is confirmed.',
    filters: [
      { param: 'destinationId', label: 'Tour', options: tours.map((tour) => ({ value: String(tour.value), label: tour.label })) },
      { param: 'status', label: 'Status', options: [{ value: 'open', label: 'Open' }, { value: 'closed', label: 'Closed' }] },
    ],
    columns: [
      { key: 'destinationName', label: 'Tour' },
      { key: 'startDate', label: 'Starts', kind: 'date' },
      { key: 'endDate', label: 'Ends', kind: 'date' },
      { key: 'priceInr', label: 'Price', kind: 'money' },
      { key: 'seatsTotal', label: 'Seats' },
      { key: 'seatsConfirmed', label: 'Confirmed' },
      { key: 'status', label: 'Status', kind: 'status' },
    ],
    rowTitle: (row) => `the ${row.startDate} departure of ${row.destinationName}`,
    fields: [
      { key: 'destinationId', label: 'Tour', type: 'select', required: true, full: true, options: tours },
      { key: 'startDate', label: 'Start date', type: 'date', required: true },
      { key: 'endDate', label: 'End date', type: 'date', hint: 'Leave blank to work it out from the tour length.' },
      { key: 'priceInr', label: 'Price per person (₹)', type: 'number', hint: "Leave blank to use the tour's normal price." },
      { key: 'seatsTotal', label: 'Total seats', type: 'number', hint: 'Leave blank if you do not track seats.' },
      { key: 'status', label: 'Status', type: 'select', defaultValue: 'open', options: [{ value: 'open', label: 'Open' }, { value: 'closed', label: 'Closed' }] },
      { key: 'notes', label: 'Notes', type: 'text' },
    ],
  };
}

export function photosConfig(tours: Option[]): CrudConfig {
  return {
    resource: 'package-images',
    singular: 'Photo',
    description: "Extra photos for a tour's gallery. Itinerary day photos are included automatically.",
    filters: [{ param: 'destinationId', label: 'Tour', options: tours.map((tour) => ({ value: String(tour.value), label: tour.label })) }],
    columns: [
      { key: 'url', label: 'Photo', kind: 'image' },
      { key: 'destinationName', label: 'Tour' },
      { key: 'caption', label: 'Caption' },
      { key: 'displayOrder', label: 'Order' },
    ],
    fields: [
      { key: 'destinationId', label: 'Tour', type: 'select', required: true, full: true, options: tours },
      { key: 'url', label: 'Photo', type: 'image', required: true, folder: 'packages' },
      { key: 'caption', label: 'Caption', type: 'text', full: true },
      { key: 'displayOrder', label: 'Display order', type: 'number', defaultValue: 0 },
    ],
  };
}

const BOOKING_STATUS_OPTIONS = [
  { value: 'pending', label: 'New request' },
  { value: 'contacted', label: 'Contacted' },
  { value: 'confirmed', label: 'Confirmed' },
  { value: 'completed', label: 'Completed' },
  { value: 'cancelled', label: 'Cancelled' },
];

export const BOOKINGS_CONFIG: CrudConfig = {
  resource: 'bookings',
  singular: 'Booking request',
  description: 'Requests sent from the website. Customers are told a request is not confirmed until your team confirms it.',
  searchable: true,
  canCreate: false,
  canDelete: false,
  filters: [
    { param: 'status', label: 'Status', options: BOOKING_STATUS_OPTIONS.map((option) => ({ value: option.value, label: option.label })) },
    {
      param: 'paymentStatus',
      label: 'Payment',
      options: [
        { value: 'unpaid', label: 'Unpaid' },
        { value: 'pending', label: 'Payment in progress' },
        { value: 'paid', label: 'Paid' },
        { value: 'failed', label: 'Failed' },
        { value: 'refunded', label: 'Refunded' },
      ],
    },
  ],
  columns: [
    { key: 'reference', label: 'Reference' },
    { key: 'createdAt', label: 'Received', kind: 'date' },
    { key: 'fullName', label: 'Customer' },
    { key: 'phone', label: 'Phone' },
    { key: 'email', label: 'Email' },
    { key: 'destinationName', label: 'Tour' },
    { key: 'travelDate', label: 'Travel date', kind: 'date' },
    { key: 'travelers', label: 'People' },
    { key: 'notes', label: 'Customer notes' },
    { key: 'adminNotes', label: 'Internal notes' },
    { key: 'status', label: 'Status', kind: 'status' },
    { key: 'paymentStatus', label: 'Payment', kind: 'status' },
    { key: 'totalAmount', label: 'Total', kind: 'money' },
    { key: 'amountPaid', label: 'Paid so far', kind: 'money' },
  ],
  fields: [
    { key: 'status', label: 'Status', type: 'select', full: true, options: BOOKING_STATUS_OPTIONS, hint: 'Choose Confirmed only after you have agreed the booking with the customer.' },
    { key: 'adminNotes', label: 'Internal notes', type: 'textarea', hint: 'Only staff can see these.' },
  ],
};

const ENQUIRY_STATUS_OPTIONS = [
  { value: 'new', label: 'New' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'resolved', label: 'Resolved' },
  { value: 'closed', label: 'Closed' },
];

export const ENQUIRIES_CONFIG: CrudConfig = {
  resource: 'enquiries',
  singular: 'Enquiry',
  description: 'Messages sent from the contact, home and tour page forms.',
  searchable: true,
  canCreate: false,
  filters: [{ param: 'status', label: 'Status', options: ENQUIRY_STATUS_OPTIONS.map((option) => ({ value: option.value, label: option.label })) }],
  columns: [
    { key: 'createdAt', label: 'Received', kind: 'date' },
    { key: 'name', label: 'Name' },
    { key: 'phone', label: 'Phone' },
    { key: 'email', label: 'Email' },
    { key: 'destinationName', label: 'Tour' },
    { key: 'subject', label: 'Subject' },
    { key: 'message', label: 'Message' },
    { key: 'adminNotes', label: 'Internal notes' },
    { key: 'status', label: 'Status', kind: 'status' },
  ],
  rowTitle: (row) => `the enquiry from ${row.name}`,
  fields: [
    { key: 'status', label: 'Status', type: 'select', full: true, options: ENQUIRY_STATUS_OPTIONS },
    { key: 'adminNotes', label: 'Internal notes', type: 'textarea', hint: 'Only staff can see these.' },
  ],
};

export const REVIEWS_CONFIG: CrudConfig = {
  resource: 'reviews',
  singular: 'Review',
  description: 'Reviews submitted on the website appear publicly only after you approve them.',
  searchable: true,
  canCreate: false,
  filters: [{ param: 'isApproved', label: 'State', options: [{ value: 'false', label: 'Waiting for approval' }, { value: 'true', label: 'Approved' }] }],
  columns: [
    { key: 'destinationName', label: 'Tour' },
    { key: 'user_name', label: 'Name' },
    { key: 'rating', label: 'Rating' },
    { key: 'comment', label: 'Review' },
    { key: 'isApproved', label: 'Approved', kind: 'bool' },
  ],
  rowTitle: (row) => `the review by ${row.user_name}`,
  rowActions: [
    { label: 'Approve', patch: { isApproved: true }, showWhen: (row) => !row.isApproved },
    { label: 'Hide', patch: { isApproved: false }, showWhen: (row) => row.isApproved },
  ],
  fields: [
    { key: 'user_name', label: 'Name', type: 'text' },
    { key: 'rating', label: 'Rating (1 to 5)', type: 'number' },
    { key: 'comment', label: 'Review', type: 'textarea' },
    { key: 'isApproved', label: 'Show on website', type: 'checkbox' },
  ],
};

export const TESTIMONIALS_CONFIG: CrudConfig = {
  resource: 'testimonials',
  singular: 'Testimonial',
  description: 'Quotes shown on the home page. Only publish words a real customer has given you permission to use.',
  searchable: true,
  columns: [
    { key: 'name', label: 'Name' },
    { key: 'city', label: 'City' },
    { key: 'tourName', label: 'Tour' },
    { key: 'quote', label: 'Quote' },
    { key: 'rating', label: 'Rating' },
    { key: 'isActive', label: 'Visible', kind: 'bool' },
  ],
  fields: [
    { key: 'name', label: 'Name', type: 'text', required: true },
    { key: 'city', label: 'City', type: 'text', required: true },
    { key: 'tourName', label: 'Tour', type: 'text' },
    { key: 'rating', label: 'Rating (1 to 5)', type: 'number', defaultValue: 5 },
    { key: 'quote', label: 'Quote', type: 'textarea', required: true },
    ...ACTIVE_FIELDS,
  ],
};

export const FEATURES_CONFIG: CrudConfig = {
  resource: 'features',
  singular: 'Reason',
  description: 'The "Why travel with us" points on the home page. Only list what you can deliver on every trip.',
  columns: [
    { key: 'title', label: 'Title' },
    { key: 'text', label: 'Description' },
    { key: 'iconType', label: 'Icon' },
    { key: 'isActive', label: 'Visible', kind: 'bool' },
  ],
  fields: [
    { key: 'title', label: 'Title', type: 'text', required: true },
    {
      key: 'iconType', label: 'Icon', type: 'select', defaultValue: 'shield',
      options: [
        { value: 'shield', label: 'Shield' }, { value: 'guide', label: 'Compass' }, { value: 'hotel', label: 'Bed' },
        { value: 'price', label: 'Price tag' }, { value: 'car', label: 'Car' }, { value: 'support', label: 'Headset' },
        { value: 'users', label: 'People' }, { value: 'pin', label: 'Map pin' },
      ],
    },
    { key: 'text', label: 'Description', type: 'textarea', required: true },
    ...ACTIVE_FIELDS,
  ],
};

export const FAQS_CONFIG: CrudConfig = {
  resource: 'faqs',
  singular: 'FAQ',
  searchable: true,
  columns: [
    { key: 'q', label: 'Question' },
    { key: 'a', label: 'Answer' },
    { key: 'isActive', label: 'Visible', kind: 'bool' },
  ],
  rowTitle: (row) => `"${row.q}"`,
  fields: [
    { key: 'q', label: 'Question', type: 'text', required: true, full: true },
    { key: 'a', label: 'Answer', type: 'textarea', required: true },
    ...ACTIVE_FIELDS,
  ],
};

export const SUBSCRIBERS_CONFIG: CrudConfig = {
  resource: 'subscribers',
  singular: 'Subscriber',
  canCreate: false,
  columns: [
    { key: 'email', label: 'Email' },
    { key: 'createdAt', label: 'Subscribed', kind: 'date' },
  ],
  rowTitle: (row) => row.email,
  fields: [],
};

export const HOMEPAGE_SECTIONS: SettingsSection[] = [
  {
    title: 'Hero (used when there are no active banners)',
    fields: [
      { key: 'heroEyebrow', label: 'Small heading' },
      { key: 'heroTitle', label: 'Main heading' },
      { key: 'heroSubtitle', label: 'Introduction', type: 'textarea' },
      { key: 'searchPlaceholder', label: 'Search box placeholder' },
    ],
  },
  {
    title: 'Section headings',
    fields: [
      { key: 'destinationsEyebrow', label: 'Destinations: small heading' },
      { key: 'destinationsTitle', label: 'Destinations: heading' },
      { key: 'destinationsSubtitle', label: 'Destinations: introduction' },
      { key: 'packagesEyebrow', label: 'Popular tours: small heading' },
      { key: 'packagesTitle', label: 'Popular tours: heading' },
      { key: 'packagesSubtitle', label: 'Popular tours: introduction' },
      { key: 'whyEyebrow', label: 'Why us: small heading' },
      { key: 'whyTitle', label: 'Why us: heading' },
      { key: 'testimonialsEyebrow', label: 'Testimonials: small heading' },
      { key: 'testimonialsTitle', label: 'Testimonials: heading' },
      { key: 'galleryEyebrow', label: 'Gallery: small heading' },
      { key: 'galleryTitle', label: 'Gallery: heading' },
      { key: 'faqEyebrow', label: 'FAQ: small heading' },
      { key: 'faqTitle', label: 'FAQ: heading' },
      { key: 'enquiryEyebrow', label: 'Enquiry form: small heading' },
      { key: 'enquiryTitle', label: 'Enquiry form: heading' },
      { key: 'enquirySubtitle', label: 'Enquiry form: introduction', type: 'textarea' },
    ],
  },
  {
    title: 'How it works',
    fields: [
      { key: 'howEyebrow', label: 'Small heading' },
      { key: 'howTitle', label: 'Heading' },
    ],
    repeater: {
      key: 'howSteps',
      label: 'Steps',
      addLabel: 'Add step',
      itemFields: [
        { key: 'title', label: 'Step title' },
        { key: 'text', label: 'Step description', type: 'textarea' },
      ],
    },
  },
];

export const SEO_SECTIONS: SettingsSection[] = [
  {
    title: 'Search engines and link previews',
    fields: [
      { key: 'siteName', label: 'Site name' },
      { key: 'defaultTitle', label: 'Home page title', hint: 'Shown in search results. Aim for under 60 characters.' },
      { key: 'defaultDescription', label: 'Default description', type: 'textarea', hint: 'Aim for under 160 characters.' },
      { key: 'ogImage', label: 'Default sharing image', hint: 'Path to an image, such as assets/images/hero/kedarnath.jpg' },
    ],
  },
];

export const POLICY_SECTIONS: SettingsSection[] = [
  {
    title: 'Policy pages (linked from the footer)',
    repeater: {
      key: 'pages',
      label: 'Pages',
      addLabel: 'Add page',
      itemFields: [
        { key: 'title', label: 'Title' },
        { key: 'slug', label: 'URL slug', hint: 'Lowercase words with hyphens, such as refund-policy.' },
        { key: 'content', label: 'Content', type: 'textarea', hint: 'Leave a blank line between paragraphs.' },
      ],
    },
  },
];
