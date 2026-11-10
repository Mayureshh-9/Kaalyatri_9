import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { AdminApiService } from '../../../services/admin-api.service';
import { AdminAuthService } from '../../../services/admin-auth.service';
import { Destination, ItineraryDay, ParsedItinerary } from '../../../models/destination.model';

type ActiveViewTab = 'builder' | 'preview' | 'raw';
type ThemeStyle = 'royal-gold' | 'imperial-parchment' | 'cosmic-chronos';

@Component({
  selector: 'app-itinerary-converter',
  templateUrl: './itinerary-converter.component.html',
  styleUrls: ['./itinerary-converter.component.scss']
})
export class ItineraryConverterComponent implements OnInit {
  // Navigation & View
  activeView: ActiveViewTab = 'builder';
  activeTheme: ThemeStyle = 'royal-gold';
  isDragging = false;
  uploading = false;
  saving = false;
  toast: { message: string; type: 'success' | 'error' | 'info' } | null = null;

  // Selected file metadata
  selectedFile: File | null = null;
  uploadedFileName = '';
  uploadedFileSizeKb = 0;
  rawExtractedText = '';

  // Parsed and editable itinerary data
  itinerary: ParsedItinerary = this.createDefaultItinerary();

  // Destination Master Integration
  destinations: Destination[] = [];
  targetDestinationId: number | 'new' = 'new';
  referenceCode = '';

  constructor(
    private adminApi: AdminApiService,
    private auth: AdminAuthService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.generateReferenceCode();
    this.loadDestinations();
  }

  generateReferenceCode(): void {
    const random = Math.floor(1000 + Math.random() * 9000);
    const year = new Date().getFullYear();
    this.referenceCode = `KY-ITIN-${year}-${random}`;
  }

  loadDestinations(): void {
    this.adminApi.getDestinations().subscribe({
      next: (res) => {
        if (res.data) {
          this.destinations = res.data;
        }
      },
      error: () => {
        // silently handle or fallback
      }
    });
  }

  createDefaultItinerary(): ParsedItinerary {
    return {
      fileName: 'default-template.pdf',
      pageCount: 1,
      title: 'Varanasi & Ayodhya Sacred Heritage Voyage',
      subtitle: 'A Spiritual Awakening through the Ancient Sanctums of Kashi & Kosala',
      durationDays: 5,
      durationNights: 4,
      route: 'Varanasi → Sarnath → Prayagraj → Ayodhya',
      era: 'Timeless Vedic & Ramayana Era',
      hotelCategory: 'Luxury Heritage Haveli & 5-Star River Suites',
      vehicleType: 'Private Chauffeur-Driven AC Luxury Innova Crysta',
      priceEstimate: 24500,
      days: [
        {
          day_number: 1,
          title: 'Arrival in Varanasi & Twilight Ganga Aarti',
          description: 'Arrival at Lal Bahadur Shastri Airport or Varanasi Junction. Warm traditional garland welcome and transfer to your riverfront heritage palace. In the evening, witness the soul-stirring Dashashwamedh Ghat Maha Aarti from a private flower-decked royal bajra boat.',
          meals: 'Dinner at Royal Dining Hall',
          stay: 'BrijRama Palace / Taj Nadesar Palace',
          activities: [
            'Traditional garland & aarti welcome',
            'Check-in and leisure in heritage river suite',
            'Private royal boat cruise for Twilight Maha Aarti'
          ]
        },
        {
          day_number: 2,
          title: 'Subah-e-Banaras, Kashi Vishwanath & Sarnath',
          description: 'Early morning sunrise boat ride on the sacred Ganges observing ancient morning rituals. VIP priority darshan at the golden sanctum of Kashi Vishwanath Jyotirlinga and Annapurna Temple. Post lunch, scenic excursion to Deer Park, Sarnath where Lord Buddha preached his first sermon.',
          meals: 'Breakfast & Traditional Banarasi Thali Dinner',
          stay: 'BrijRama Palace Varanasi',
          activities: [
            'Subah-e-Banaras sunrise musical aarti',
            'VIP pass to Kashi Vishwanath Golden Temple',
            'Guided heritage walk through ancient gallis',
            'Sarnath Dhamek Stupa & Archaeological Museum'
          ]
        },
        {
          day_number: 3,
          title: 'Varanasi to Prayagraj Triveni Sangam',
          description: 'After breakfast, embark on a scenic highway drive to Prayagraj. Board a private boat to the holy Triveni Sangam (confluence of Ganga, Yamuna and invisible Saraswati). Visit the historic Akbar Fort, sacred Patalpuri Temple, and the immortal Akshayavat tree.',
          meals: 'Breakfast & Regional Lunch included',
          stay: 'Kanha Shyam Heritage Hotel, Prayagraj',
          activities: [
            'Holy dip & private boat puja at Triveni Sangam',
            'Visit to sacred Bade Hanuman Ji Mandir',
            'Anand Bhavan & Swaraj Bhavan historic tour'
          ]
        },
        {
          day_number: 4,
          title: 'Sacred Ayodhya & Shri Ram Janmabhoomi Darshan',
          description: 'Morning drive to the timeless city of Ayodhya along the sacred Sarayu River. Experience VIP expedited darshan at the magnificent Shri Ram Janmabhoomi Mandir. Visit Hanuman Garhi and Kanak Bhawan palace presented by Queen Kaikeyi to Devi Sita.',
          meals: 'Breakfast & Sattvic Awadhi Dinner',
          stay: 'The Sarayu Luxury Palace Resort, Ayodhya',
          activities: [
            'VIP Darshan at Shri Ram Janmabhoomi Temple',
            'Ascend 76 steps to sacred Hanuman Garhi',
            'Evening Sarayu River Aarti with floating earthen lamps'
          ]
        },
        {
          day_number: 5,
          title: 'Ayodhya Heritage Walk & Grand Departure',
          description: 'Gentle sunrise stroll along Ram Ki Paidi and Dashrath Mahal. Relish authentic royal temple breakfast. Enjoy leisure shopping for sacred souvenirs, Ayodhya peda, and handcrafted attar before transfer to Ayodhya Maharishi Valmiki Airport or Varanasi for your homeward journey.',
          meals: 'Royal Temple Breakfast',
          stay: 'Departure',
          activities: [
            'Morning visit to Dashrath Mahal & Guptar Ghat',
            'KaalYatri souvenir gift presentation',
            'Private airport transfer with assistance'
          ]
        }
      ],
      inclusions: [
        '4 Nights accommodation in verified luxury 5-star & heritage hotels',
        'Daily gourmet breakfast and curated royal culinary experiences as per itinerary',
        'Chauffeur-driven private luxury AC Innova Crysta throughout the journey',
        'Exclusive VIP priority temple darshan passes for Kashi Vishwanath & Ram Janmabhoomi',
        'Private chartered royal bajra boat for Ganga Aarti and Sangam ceremonies',
        'Kaalyatri tour escort and local guide',
        'All highway tolls, state passenger taxes, airport parking, and driver allowances'
      ],
      exclusions: [
        'Airfare or Train tickets to and from Varanasi / Ayodhya',
        'Personal expenses such as laundry, telephone, and room mini-bar',
        'Special personalized priestly puja rituals or dakshina (optional)',
        'Camera, drone, and specialized videography permits',
        'Any services not specifically mentioned in the itinerary inclusions'
      ],
      highlights: [
        'Exclusive Private Boat for Varanasi Dashashwamedh Twilight Maha Aarti',
        'VIP Expedited Darshan at Kashi Vishwanath & Shri Ram Janmabhoomi',
        'Sacred Confluence Holy Boat Ritual at Prayagraj Triveni Sangam',
        'Stay at centuries-old riverfront heritage palaces',
        'Immersion with certified Vedic scholars and heritage storytellers'
      ],
      notes: [
        'All guests are required to carry Government-approved photo identity (Aadhaar / Passport).',
        'Traditional modest dress code (dhoti-kurta / saree / salwar) is strictly recommended for sanctum darshans.',
        'Itinerary sequence may be smoothly adapted by your tour director to provide the most peaceful darshan experience.'
      ],
      rawText: ''
    };
  }

  // Drag and drop handlers
  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = true;
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;

    if (event.dataTransfer?.files && event.dataTransfer.files.length > 0) {
      const file = event.dataTransfer.files[0];
      this.handleFileSelected(file);
    }
  }

  onFileChange(event: Event): void {
    const input = event.target as HTMLInputElement;
    if (input.files && input.files.length > 0) {
      this.handleFileSelected(input.files[0]);
    }
  }

  handleFileSelected(file: File): void {
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (ext !== 'pdf') {
      this.showToast('Please select a valid PDF file (.pdf)', 'error');
      return;
    }

    this.selectedFile = file;
    this.uploadedFileName = file.name;
    this.uploadedFileSizeKb = Math.round(file.size / 1024);
    this.uploadAndParsePdf();
  }

  uploadAndParsePdf(): void {
    if (!this.selectedFile) return;

    this.uploading = true;
    this.showToast('Uploading & converting PDF to KaalYatri theme...', 'info');

    this.adminApi.parseItineraryPdf(this.selectedFile).subscribe({
      next: (res) => {
        this.uploading = false;
        if (res.status === 1 && res.data) {
          this.itinerary = res.data;
          this.rawExtractedText = res.data.rawText || '';
          this.activeView = 'preview';
          this.showToast(`Converted "${this.uploadedFileName}" successfully!`, 'success');
        } else {
          this.showToast(res.message || 'Failed to parse PDF', 'error');
        }
      },
      error: (err) => {
        this.uploading = false;
        const msg = err.error?.message || 'Error uploading or processing PDF file.';
        this.showToast(msg, 'error');
      }
    });
  }

  reParseRawText(): void {
    if (!this.rawExtractedText.trim()) {
      this.showToast('No raw text to re-parse. Paste or edit text first.', 'error');
      return;
    }

    this.uploading = true;
    this.adminApi.parseItineraryText(this.rawExtractedText, this.itinerary.title, this.uploadedFileName || 'custom.txt').subscribe({
      next: (res) => {
        this.uploading = false;
        if (res.status === 1 && res.data) {
          this.itinerary = res.data;
          this.activeView = 'preview';
          this.showToast('Text re-parsed and updated in KaalYatri template!', 'success');
        } else {
          this.showToast(res.message || 'Could not parse text', 'error');
        }
      },
      error: (err) => {
        this.uploading = false;
        this.showToast(err.error?.message || 'Failed to parse text', 'error');
      }
    });
  }

  // Quick Preset Samples for Testing
  loadSample(sampleType: 'kashmir' | 'varanasi' | 'rajasthan'): void {
    if (sampleType === 'varanasi') {
      this.itinerary = this.createDefaultItinerary();
      this.uploadedFileName = 'Varanasi_Ayodhya_Sacred_Circuit.pdf';
      this.uploadedFileSizeKb = 142;
      this.rawExtractedText = this.buildSampleRawText(this.itinerary);
      this.showToast('Loaded Varanasi & Ayodhya 5D/4N Sacred Circuit sample!', 'success');
      this.activeView = 'preview';
    } else if (sampleType === 'kashmir') {
      this.itinerary = {
        fileName: 'Kashmir_Valley_Paradise_Tour.pdf',
        pageCount: 3,
        title: 'Kashmir Valley & Gulmarg Tour',
        subtitle: 'An Alpine Fairytale across Dal Lake, Meadows of Flowers & Betaab Valley',
        durationDays: 6,
        durationNights: 5,
        route: 'Srinagar → Gulmarg → Pahalgam → Sonamarg → Srinagar',
        era: 'Royal Mughal Paradise Era',
        hotelCategory: 'Luxury Cedar Houseboats & Mountain Pine Resorts',
        vehicleType: 'Private Luxury AC Innova Crysta',
        priceEstimate: 32000,
        days: [
          {
            day_number: 1,
            title: 'Srinagar Arrival & Dal Lake Sunset Shikara',
            description: 'Arrive at Sheikh ul-Alam International Airport Srinagar. Traditional Kashmiri Kahwa welcome. Check-in to your hand-carved cedarwood luxury houseboat on Dal Lake. Enjoy a serene sunset Shikara ride across Floating Flower Gardens and Char Chinar.',
            meals: 'Wazwan Samovar Dinner',
            stay: 'Luxury Super Deluxe Houseboat, Dal Lake',
            activities: ['Kahwa tea welcome', '2-hour sunset Shikara cruise', 'Mughal Nishat Bagh visit']
          },
          {
            day_number: 2,
            title: 'Srinagar to Gulmarg Meadow of Flowers',
            description: 'Drive along pine-draped mountain passes to Gulmarg (2,730m). Board the famous Gulmarg Gondola Cable Car ascending to Kongdoori Phase 1 and Apharwat Peak Phase 2. Enjoy breathtaking views of the Pir Panjal range.',
            meals: 'Breakfast & Mountain View Dinner',
            stay: 'The Khyber Himalayan Resort & Spa / Grand Mumtaz',
            activities: ['Scenic drive past Tanmarg', 'Gondola Cable Car ride Phase 1 & 2', 'Golf Course walk']
          },
          {
            day_number: 3,
            title: 'Gulmarg to Pahalgam Valley of Shepherds',
            description: 'Morning journey to Pahalgam via the legendary saffron fields of Pampore and historic Avantipur temple ruins. Settle into your riverside chalet nestled among aromatic pine forests along the roaring Lidder River.',
            meals: 'Breakfast & Kashmiri Dinner',
            stay: 'Pahalgam Pine Retreat / Kolahoi Green Resort',
            activities: ['Saffron fields photo stop', 'Ruins of 9th Century Avantiswami Temple', 'Evening walk by Lidder River']
          },
          {
            day_number: 4,
            title: 'Betaab Valley, Aru & Chandanwari Exploration',
            description: 'Full day excursion to the alpine wonderlands of Betaab Valley (named after the Bollywood classic), tranquil Aru Valley, and Chandanwari, the starting point of the sacred Amarnath Yatra.',
            meals: 'Breakfast & Picnic Lunch included',
            stay: 'Pahalgam Pine Retreat',
            activities: ['Pony ride through green glades', 'Betaab Valley nature photography', 'Chandanwari snow point']
          },
          {
            day_number: 5,
            title: 'Pahalgam to Sonamarg Meadow of Gold & Srinagar',
            description: 'Excursion through Sindh valley towards Sonamarg. Witness the colossal Thajiwas Glacier with pony trek or snow sledge. Return to Srinagar for an evening exploring the old heritage bazaars for pashmina and saffron.',
            meals: 'Breakfast & Farewell Wazwan Feast',
            stay: 'Taj Vivanta Dal View / Lalit Grand Palace Srinagar',
            activities: ['Thajiwas Glacier pony ride', 'Sindh River photography', 'Heritage Lal Chowk bazaar stroll']
          },
          {
            day_number: 6,
            title: 'Shankaracharya Temple & Departure',
            description: 'Morning ascent to the historic 9th century Shankaracharya Temple offering panoramic 360-degree vistas of Srinagar and Dal Lake. Transfer to Srinagar airport with unforgettable memories of paradise on earth.',
            meals: 'Breakfast at Hotel',
            stay: 'Departure',
            activities: ['Shankaracharya Hilltop Temple visit', 'KaalYatri Kashmiri gift hamper presentation', 'Airport drop']
          }
        ],
        inclusions: [
          '5 Nights luxury accommodation (1N Houseboat + 1N Gulmarg + 2N Pahalgam + 1N Srinagar)',
          'Daily buffet breakfast and curated Wazwan dinners',
          'Private chauffeur-driven luxury vehicle for all transfers and excursions',
          'Complimentary 2-hour Shikara ride on Dal Lake with evening tea & snacks',
          'Gulmarg Gondola Phase 1 priority ticket assistance',
          'All union taxi fees in Pahalgam / Sonamarg and toll clearances'
        ],
        exclusions: [
          'Airfare to and from Srinagar',
          'Pony rides, ski gear, or sledge charges at Gulmarg / Sonamarg',
          'Personal shopping, camera permits, and laundry',
          'Meals not mentioned under Inclusions'
        ],
        highlights: [
          'Sunset Shikara Ride on Dal Lake with Kashmiri Kahwa',
          'World-famous Gulmarg Gondola Ride to Snowbound Apharwat Peak',
          'Charming Lidder River and Bollywood Betaab Valley in Pahalgam',
          'Stay in centuries-old royal cedarwood houseboats'
        ],
        notes: [
          'Carry warm clothing even during summer months as high-altitude breezes get cold.',
          'Postpaid mobile connections (Jio, Airtel, BSNL) work across Jammu & Kashmir.'
        ],
        rawText: ''
      };
      this.uploadedFileName = 'Kashmir_Valley_Paradise_Tour.pdf';
      this.uploadedFileSizeKb = 186;
      this.rawExtractedText = this.buildSampleRawText(this.itinerary);
      this.showToast('Loaded Kashmir Valley 6D/5N sample!', 'success');
      this.activeView = 'preview';
    } else if (sampleType === 'rajasthan') {
      this.itinerary = {
        fileName: 'Golden_Triangle_Royal_Heritage.pdf',
        pageCount: 2,
        title: 'Golden Triangle Royal Forts & Palaces Expedition',
        subtitle: 'From Mughal Grandeur to Rajput Valour: Delhi, Agra & the Pink City',
        durationDays: 4,
        durationNights: 3,
        route: 'New Delhi → Agra (Taj Mahal) → Jaipur → New Delhi',
        era: '16th Century Royal Mughal & Rajput Era',
        hotelCategory: '5-Star Heritage Palaces & Luxury Havelis',
        vehicleType: 'Private Chauffeur AC Luxury Sedan / Innova',
        priceEstimate: 19500,
        days: [
          {
            day_number: 1,
            title: 'Delhi Imperial Monuments to Agra City of Love',
            description: 'Morning pickup from Delhi. Explore Qutub Minar, Humayun Tomb and drive past India Gate and Rashtrapati Bhavan. Afternoon drive via Yamuna Expressway to Agra. Sunset view of the Taj Mahal from Mehtab Bagh across Yamuna.',
            meals: 'Mughlai Dinner included',
            stay: 'ITC Mughal / Courtyard by Marriott Agra',
            activities: ['UNESCO Qutub Minar tour', 'Drive along Rajpath & Parliament', 'Mehtab Bagh sunset Taj view']
          },
          {
            day_number: 2,
            title: 'Sunrise Taj Mahal, Agra Fort & Fatehpur Sikri',
            description: 'Early sunrise VIP visit to the ethereal Taj Mahal as morning light paints the white marble in amber hues. Tour the colossal red sandstone Agra Fort. Drive towards Jaipur with an en-route guided stop at the abandoned Mughal capital Fatehpur Sikri.',
            meals: 'Breakfast & Rajasthani Welcome Dinner',
            stay: 'Shahpura Haveli / Trident Jaipur',
            activities: ['Sunrise Taj Mahal entry with escort', 'Agra Fort royal chambers tour', 'Buland Darwaza at Fatehpur Sikri']
          },
          {
            day_number: 3,
            title: 'Jaipur: Amber Fort, Hawa Mahal & City Palace',
            description: 'Ascend to the hilltop Amber Fort with its mirror-inlaid Sheesh Mahal. Photo stop at the wind-palace Hawa Mahal. Afternoon visit to the City Palace and ancient celestial instruments at Jantar Mantar observatory.',
            meals: 'Breakfast & Traditional Thali Lunch',
            stay: 'Shahpura Haveli Jaipur',
            activities: ['Amber Fort mirror palace tour', 'Hawa Mahal photo stop', 'Jantar Mantar UNESCO observatory']
          },
          {
            day_number: 4,
            title: 'Nahargarh Panorama & Return to Delhi',
            description: 'Morning scenic drive up to Nahargarh Fort for a breathtaking panoramic view of the Pink City. Savor traditional royal lassi at MI Road. Comfortable afternoon expressway drive back to Delhi for your departure flight or train.',
            meals: 'Breakfast at Palace',
            stay: 'Departure',
            activities: ['Nahargarh Fort panoramic sunrise', 'Blue pottery artisan workshop', 'Return transfer to Delhi Airport']
          }
        ],
        inclusions: [
          '3 Nights luxury 5-star palace hotel accommodation',
          'Daily sumptuous breakfast and 2 curated specialty regional dinners',
          'All monument entry tickets with expedited skip-the-line escorts',
          'Private dedicated AC luxury vehicle for entire inter-city circuit',
          'Government approved bilingual heritage storytellers in Delhi, Agra, Jaipur'
        ],
        exclusions: [
          'Airfare or Train tickets to Delhi',
          'Camera / Video shooting permits at monuments',
          'Personal shopping and gratuities to guides/drivers'
        ],
        highlights: [
          'Magical Sunrise at the Taj Mahal before public crowds arrive',
          'Elephant / Jeep ride up to the formidable ramparts of Amber Fort',
          'Walk through the abandoned ghost city of Emperor Akbar at Fatehpur Sikri'
        ],
        notes: [
          'The Taj Mahal remains closed for general visitors on Fridays.',
          'Please preserve monument tickets handed to you by your escort for security re-checks.'
        ],
        rawText: ''
      };
      this.uploadedFileName = 'Golden_Triangle_Royal_Heritage.pdf';
      this.uploadedFileSizeKb = 110;
      this.rawExtractedText = this.buildSampleRawText(this.itinerary);
      this.showToast('Loaded Golden Triangle 4D/3N sample!', 'success');
      this.activeView = 'preview';
    }
  }

  buildSampleRawText(itin: ParsedItinerary): string {
    let text = `${itin.title}\n`;
    text += `${itin.subtitle}\n`;
    text += `Duration: ${itin.durationDays} Days / ${itin.durationNights} Nights\n`;
    text += `Route: ${itin.route}\n\n`;

    for (const d of itin.days) {
      text += `DAY ${d.day_number}: ${d.title}\n`;
      text += `${d.description}\n`;
      if (d.meals) text += `Meals: ${d.meals}\n`;
      if (d.stay) text += `Stay: ${d.stay}\n`;
      if (d.activities && d.activities.length) {
        for (const a of d.activities) {
          text += `* ${a}\n`;
        }
      }
      text += '\n';
    }

    text += 'PACKAGE INCLUDES:\n';
    for (const inc of itin.inclusions) {
      text += `* ${inc}\n`;
    }
    text += '\nPACKAGE EXCLUDES:\n';
    for (const exc of itin.exclusions) {
      text += `* ${exc}\n`;
    }
    text += '\nIMPORTANT NOTES:\n';
    for (const note of itin.notes) {
      text += `* ${note}\n`;
    }

    return text;
  }

  // Day editor functions
  addDay(): void {
    const nextDayNum = this.itinerary.days.length + 1;
    this.itinerary.days.push({
      day_number: nextDayNum,
      title: `Day ${nextDayNum} Sightseeing & Discovery`,
      description: 'Morning exploration of local heritage sites followed by cultural interaction and leisure.',
      meals: 'Breakfast included',
      stay: 'Heritage Hotel',
      activities: ['Guided morning heritage tour', 'Local handicraft interaction']
    });
    this.itinerary.durationDays = this.itinerary.days.length;
    this.itinerary.durationNights = Math.max(1, this.itinerary.days.length - 1);
    this.showToast(`Day ${nextDayNum} added`, 'info');
  }

  removeDay(index: number): void {
    if (this.itinerary.days.length <= 1) {
      this.showToast('At least one day is required in the itinerary.', 'error');
      return;
    }
    this.itinerary.days.splice(index, 1);
    // Renumber days
    this.itinerary.days.forEach((d, idx) => (d.day_number = idx + 1));
    this.itinerary.durationDays = this.itinerary.days.length;
    this.itinerary.durationNights = Math.max(1, this.itinerary.days.length - 1);
    this.showToast('Day removed and schedule renumbered', 'info');
  }

  addInclusion(): void {
    this.itinerary.inclusions.push('New included service or amenity');
  }

  removeInclusion(index: number): void {
    this.itinerary.inclusions.splice(index, 1);
  }

  addExclusion(): void {
    this.itinerary.exclusions.push('New excluded item or personal charge');
  }

  removeExclusion(index: number): void {
    this.itinerary.exclusions.splice(index, 1);
  }

  addHighlight(): void {
    this.itinerary.highlights.push('New memorable experience highlight');
  }

  removeHighlight(index: number): void {
    this.itinerary.highlights.splice(index, 1);
  }

  addNote(): void {
    this.itinerary.notes.push('New travel advisory or guideline');
  }

  removeNote(index: number): void {
    this.itinerary.notes.splice(index, 1);
  }

  addActivity(day: ItineraryDay): void {
    if (!day.activities) day.activities = [];
    day.activities.push('New highlight activity');
  }

  removeActivity(day: ItineraryDay, index: number): void {
    if (day.activities) {
      day.activities.splice(index, 1);
    }
  }

  trackByIndex(index: number): number {
    return index;
  }

  // Print and Export
  printTemplate(): void {
    window.print();
  }

  copyHtml(): void {
    const el = document.getElementById('kaalyatri-template-render');
    if (!el) {
      this.showToast('Template element not found to copy', 'error');
      return;
    }

    const htmlContent = `
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>${this.itinerary.title} - KaalYatri</title>
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    body { margin: 0; padding: 20px; font-family: 'Inter', sans-serif; background: #07060a; color: #f6efe0; }
    ${this.getInlineCss()}
  </style>
</head>
<body>
  ${el.innerHTML}
</body>
</html>
    `;

    navigator.clipboard.writeText(htmlContent).then(() => {
      this.showToast('Copied full KaalYatri HTML template to clipboard! 📋', 'success');
    }).catch(() => {
      this.showToast('Unable to copy to clipboard', 'error');
    });
  }

  downloadJson(): void {
    const jsonStr = JSON.stringify(this.itinerary, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${this.slugify(this.itinerary.title)}-kaalyatri-itinerary.json`;
    a.click();
    URL.revokeObjectURL(url);
    this.showToast('Downloaded itinerary JSON file!', 'success');
  }

  saveToDestinationMaster(replaceExisting = false): void {
    this.saving = true;
    const payload = {
      destinationId: this.targetDestinationId,
      title: this.itinerary.title,
      subtitle: this.itinerary.subtitle,
      durationDays: this.itinerary.durationDays,
      route: this.itinerary.route,
      era: this.itinerary.era,
      priceEstimate: this.itinerary.priceEstimate,
      highlights: this.itinerary.highlights,
      days: this.itinerary.days,
      overwriteExisting: replaceExisting
    };

    this.adminApi.saveItineraryToDestination(payload).subscribe({
      next: (res) => {
        this.saving = false;
        if (res.status === 1) {
          this.showToast(res.message || 'Saved to Destination Master!', 'success');
          this.loadDestinations();
        } else {
          this.showToast(res.message || 'Failed to save itinerary', 'error');
        }
      },
      error: (err) => {
        this.saving = false;
        // The server refuses to replace existing days unless the admin has agreed to it.
        if (err.status === 409 && !replaceExisting) {
          if (window.confirm(`${err.error?.message} Replace the existing days?`)) {
            this.saveToDestinationMaster(true);
          }
          return;
        }
        this.showToast(err.error?.message || 'Error saving to destination master', 'error');
      }
    });
  }

  slugify(text: string): string {
    return text
      .toLowerCase()
      .replace(/[^\w ]+/g, '')
      .replace(/ +/g, '-');
  }

  showToast(message: string, type: 'success' | 'error' | 'info' = 'info'): void {
    this.toast = { message, type };
    setTimeout(() => {
      if (this.toast?.message === message) {
        this.toast = null;
      }
    }, 4500);
  }

  getInlineCss(): string {
    return `
      .ky-doc { max-width: 900px; margin: 0 auto; background: #0c0a12; border: 1px solid rgba(245,197,66,0.25); border-radius: 16px; padding: 36px; }
      .ky-header { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid rgba(245,197,66,0.3); padding-bottom: 20px; }
      .ky-logo { font-family: 'Cinzel', serif; font-size: 28px; font-weight: 800; color: #f6efe0; }
      .ky-gold { color: #f5c542; }
      .ky-day-card { background: rgba(255,215,130,0.04); border: 1px solid rgba(245,197,66,0.18); border-radius: 12px; padding: 20px; margin-bottom: 16px; }
      .ky-day-pill { display: inline-block; background: linear-gradient(135deg, #b8860b, #f5c542); color: #07060a; font-weight: 800; padding: 4px 12px; border-radius: 20px; font-size: 13px; }
    `;
  }
}
