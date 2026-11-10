"""Fill a brand-new, empty database with starter tour content.

Run:  alembic upgrade head && python seed.py
Then: python create_admin.py
"""
from app import create_app
from models import (
    db,
    Booking,
    Destination,
    TourItinerary,
    Review,
    TourCategory,
    TravelRegion,
    HeroBanner,
    PlatformFeature,
    Testimonial,
    Faq,
    GalleryImage,
)


DESTINATIONS = [
    {
        "name": "Kedarnath — Sacred Himalayan Shrine",
        "era": "Vedic Himalayas",
        "year_label": "8th Century CE",
        "location": "Uttarakhand",
        "category": "dham",
        "rating": 4.9,
        "short_description": "Sacred Himalayan shrine nestled among snow-capped peaks, part of the revered Char Dham circuit.",
        "description": (
            "Journey to one of the holiest shrines of Lord Shiva situated at an altitude of 3,584m in the Garhwal Himalayas. "
            "Experience serene alpine vistas, the sacred Mandakini river, evening aarti chants resonating against glacier walls, "
            "and scenic trek or helicopter transfer with VIP priority darshan."
        ),
        "price_inr": 14999,
        "duration_days": 4,
        "difficulty": "Adventurous",
        "image_emoji": "🏔️",
        "image_url": "assets/images/destinations/kedarnath.jpg",
        "accent_color": "#f5c542",
        "highlights": "VIP Temple Darshan at 3,584m|Scenic Helicopter or Pony Trek|Evening Aarti at Mandakini Bank|Snow-Capped Himalayan Panorama",
        "is_featured": True,
    },
    {
        "name": "Badrinath — Gateway to Moksha",
        "era": "Ancient Garhwal",
        "year_label": "Vedic Antiquity",
        "location": "Uttarakhand",
        "category": "dham",
        "rating": 4.8,
        "short_description": "Ancient temple town on the banks of sacred Alaknanda, surrounded by Nar and Narayana mountain ranges.",
        "description": (
            "Nestled between the Nar and Narayana mountain peaks, Badrinath is the premier dham dedicated to Lord Vishnu. "
            "Bathe in the natural sulfur-rich Tapt Kund springs, visit Mana — the celebrated 'First Indian Village' at the Indo-Tibetan border, "
            "and witness Vyas Gufa where the Mahabharata was written."
        ),
        "price_inr": 13999,
        "duration_days": 4,
        "difficulty": "Moderate",
        "image_emoji": "🛕",
        "image_url": "assets/images/destinations/badrinath.jpg",
        "accent_color": "#d4904f",
        "highlights": "Tapt Kund Natural Hot Springs|Mana - First Indian Village Tour|Vyas Gufa Vedic Cave|Badrinath Maha-Puja Entry",
        "is_featured": True,
    },
    {
        "name": "Varanasi — Eternal Kashi & Sacred Ganga",
        "era": "Vedic Antiquity",
        "year_label": "1500 BCE",
        "location": "Uttar Pradesh",
        "category": "heritage",
        "rating": 4.9,
        "short_description": "One of the oldest continuously inhabited cities on Earth, famous for its mystical ghats and Ganga Aarti.",
        "description": (
            "Experience the spiritual heartbeat of India in Varanasi. Watch priests perform the synchronized Maha Aarti with fiery brass lamps "
            "at Dashashwamedh Ghat from a private wooden boat, wander the gilded Kashi Vishwanath Corridor, take a sunrise boat ride, "
            "and explore historic Sarnath where Gautama Buddha gave his first sermon."
        ),
        "price_inr": 8999,
        "duration_days": 3,
        "difficulty": "Easy",
        "image_emoji": "🪔",
        "image_url": "assets/images/destinations/varanasi.jpg",
        "accent_color": "#e07b39",
        "highlights": "Private Boat for Grand Ganga Aarti|Kashi Vishwanath Corridor Visit|Sunrise Subah-e-Banaras Boat Sail|Sarnath Buddhist Heritage Walk",
        "is_featured": True,
    },
    {
        "name": "Mughal Agra — Taj Mahal Genesis",
        "era": "Mughal Empire",
        "year_label": "1648 CE",
        "location": "Uttar Pradesh",
        "category": "heritage",
        "rating": 4.9,
        "short_description": "Walk through the Taj Mahal, Agra Fort, and royal Charbagh gardens at golden hour.",
        "description": (
            "Stand before the world's most poetic monument to love. Our exclusive itinerary includes sunrise entry before crowds arrive, "
            "a master artisan pietra dura marble demonstration, a royal guided walk of Emperor Akbar's sandstone Agra Fort, "
            "and a sunset vista across the Yamuna from the Mehtab Bagh gardens."
        ),
        "price_inr": 9499,
        "duration_days": 3,
        "difficulty": "Easy",
        "image_emoji": "🕌",
        "image_url": "assets/images/destinations/taj-mahal.jpg",
        "accent_color": "#26c2a8",
        "highlights": "Early Sunrise Access to Taj Mahal|Agra Fort Royal Chambers Tour|Mehtab Bagh Sunset Across Yamuna|Pietra Dura Marble Workshop",
        "is_featured": True,
    },
    {
        "name": "Jaipur — Royal Rajputana & Amber Citadel",
        "era": "Rajputana Kingdom",
        "year_label": "1727 CE",
        "location": "Rajasthan",
        "category": "heritage",
        "rating": 4.8,
        "short_description": "The Pink City — a royal tapestry of Amber Fort, Hawa Mahal, royal palaces, and living Rajput pride.",
        "description": (
            "Immerse yourself in Rajasthan's royal heritage. Scale the formidable Amber Fort in a heritage jeep, admire the intricate honeycomb lattice "
            "of Hawa Mahal, dine on authentic Dal Baati Churma at a royal palace dinner, and capture sunset from Nahargarh Fort overlooking the glowing city."
        ),
        "price_inr": 14999,
        "duration_days": 4,
        "difficulty": "Easy",
        "image_emoji": "🏰",
        "image_url": "assets/images/destinations/jaipur.jpg",
        "accent_color": "#c9356b",
        "highlights": "Amber Fort Jeep Safari|City Palace & Hawa Mahal Tour|Nahargarh Sunset Over Pink City|Chokhi Dhani Royal Rajasthani Banquet",
        "is_featured": True,
    },
    {
        "name": "Kerala Backwaters — Emerald Alleppey Houseboat",
        "era": "Malabar Coast",
        "year_label": "Spice Route",
        "location": "Kerala",
        "category": "beach",
        "rating": 4.9,
        "short_description": "Glide through emerald canals on a luxury private houseboat surrounded by coconut palms and serenity.",
        "description": (
            "Unwind in 'God's Own Country' with a private luxury kettuvallam houseboat stay in Alleppey. Feast on authentic Karimeen fish curry and appams "
            "prepared by your onboard chef, wander through misty tea estates of Munnar, and rejuvenate with traditional Kerala Ayurvedic spa massages."
        ),
        "price_inr": 17999,
        "duration_days": 5,
        "difficulty": "Easy",
        "image_emoji": "🌴",
        "image_url": "assets/images/destinations/kerala.jpg",
        "accent_color": "#28a745",
        "highlights": "Private Luxury Houseboat Night Cruise|Munnar Emerald Tea Garden Excursion|Traditional Ayurvedic Massage Session|Sunset on Vembanad Lake",
        "is_featured": True,
    },
    {
        "name": "Hampi — Vijayanagara Empire & Stone Chariot",
        "era": "Vijayanagara Empire",
        "year_label": "1509 CE",
        "location": "Karnataka",
        "category": "heritage",
        "rating": 4.8,
        "short_description": "Timeless boulder-strewn ruins of the Vijayanagara Empire — a UNESCO World Heritage wonder.",
        "description": (
            "Explore the golden capital of Emperor Krishnadevaraya. Stand in awe of the legendary Vittala Temple stone chariot and musical pillars, "
            "receive blessings at active 7th-century Virupaksha Temple, ride circular coracle boats along the Tungabhadra river, and watch golden sunset from Matanga Hill."
        ),
        "price_inr": 10999,
        "duration_days": 3,
        "difficulty": "Moderate",
        "image_emoji": "🏛️",
        "image_url": "assets/images/destinations/hampi.jpg",
        "accent_color": "#b8860b",
        "highlights": "UNESCO Vittala Stone Chariot & Musical Pillars|Virupaksha Temple Guided Walk|Coracle Boat Ride on Tungabhadra|Sunset Panorama from Matanga Hill",
        "is_featured": True,
    },
    {
        "name": "Goa — Sun-Kissed Shores & Latin Quarters",
        "era": "Indo-Portuguese Era",
        "year_label": "1510 CE",
        "location": "Goa",
        "category": "beach",
        "rating": 4.8,
        "short_description": "Sun-drenched beaches, vibrant coastal culture, and centuries of Portuguese colonial heritage.",
        "description": (
            "Discover the twin charms of North and South Goa. Stroll the pastel cobblestone lanes of Fontainhas Latin Quarter, sail on a private catamaran "
            "to spot dolphins at sunset, trek to the majestic four-tiered Dudhsagar Waterfalls, and indulge in beachfront candlelight seafood dining."
        ),
        "price_inr": 13499,
        "duration_days": 4,
        "difficulty": "Easy",
        "image_emoji": "⛵",
        "image_url": "assets/images/destinations/goa.jpg",
        "accent_color": "#00b4d8",
        "highlights": "Private Catamaran Sunset Cruise|Fontainhas Heritage Quarter Walking Tour|Dudhsagar Waterfalls Jeep Excursion|Beachfront Candlelight Seafood Feast",
        "is_featured": False,
    },
    {
        "name": "Udaipur — City of Lakes & Mewar Royalty",
        "era": "Mewar Kingdom",
        "year_label": "1559 CE",
        "location": "Rajasthan",
        "category": "heritage",
        "rating": 4.9,
        "short_description": "Venice of the East — white marble palaces shimmering on Lake Pichola, royal gardens, and Mewari legends.",
        "description": (
            "Soak in the romance of Udaipur. Sail upon Lake Pichola as the sun sets behind the Aravalli hills, explore the sprawling City Palace complex "
            "and Crystal Gallery, attend an evening Dharohar cultural folk performance at Bagore Ki Haveli, and dine overlooking illuminated island palaces."
        ),
        "price_inr": 15999,
        "duration_days": 4,
        "difficulty": "Easy",
        "image_emoji": "👑",
        "image_url": "assets/images/destinations/udaipur.jpg",
        "accent_color": "#d4904f",
        "highlights": "Private Sunset Boat Ride on Lake Pichola|City Palace & Crystal Gallery Guided Tour|Jag Mandir Island Palace Lunch|Dharohar Cultural Dance at Bagore Ki Haveli",
        "is_featured": True,
    },
    {
        "name": "Manali & Rohtang — Himalayan Alpine Wonderland",
        "era": "Western Himalayas",
        "year_label": "Colonial Era",
        "location": "Himachal Pradesh",
        "category": "hill",
        "rating": 4.7,
        "short_description": "Snow-capped mountain passes, cedar forests, adventure sports, and scenic wooden chalets.",
        "description": (
            "Experience high-altitude magic in Manali. Drive through the engineering marvel of Atal Tunnel to Lahaul valley, play in fresh snow at Solang Valley, "
            "seek peace at ancient wooden Hadimba Devi Temple amid towering deodars, and enjoy evening cafe-hopping in Old Manali beside the Beas river."
        ),
        "price_inr": 12999,
        "duration_days": 5,
        "difficulty": "Moderate",
        "image_emoji": "❄️",
        "image_url": "assets/images/destinations/manali.jpg",
        "accent_color": "#36b6ff",
        "highlights": "Atal Tunnel Drive to Lahaul Valley|Solang Valley Snow Activities & Paragliding|Hadimba Devi Ancient Temple Visit|Old Manali Riverside Cafe Crawl",
        "is_featured": False,
    },
    {
        "name": "Kashmir — Paradise Valley & Dal Lake",
        "era": "Mughal Kashmir",
        "year_label": "1619 CE",
        "location": "Jammu & Kashmir",
        "category": "hill",
        "rating": 4.9,
        "short_description": "Gulmarg snow gondolas, Srinagar houseboat stays, and Pahalgam pine meadows — truly Paradise on Earth.",
        "description": (
            "Bask in the eternal beauty of Kashmir. Sleep in a handcrafted cedar houseboat on Dal Lake with daily private Shikara rides, "
            "ride Asia's highest cable car (Gulmarg Gondola Phase 2) to snow slopes at 4,000m, stroll through Mughal Shalimar and Nishat gardens, "
            "and explore picturesque Betaab Valley in Pahalgam."
        ),
        "price_inr": 19999,
        "duration_days": 6,
        "difficulty": "Easy",
        "image_emoji": "🌸",
        "image_url": "assets/images/destinations/kashmir.jpg",
        "accent_color": "#ff5470",
        "highlights": "Luxury Houseboat Stay on Dal Lake|Private Shikara Sunset Ride with Kahwa Tea|Gulmarg Gondola Cable Car Ride to Snowline|Pahalgam Betaab Valley & Aru Valley Tour",
        "is_featured": True,
    },
    {
        "name": "Dwarka & Somnath — Western Sacred Shore",
        "era": "Krishna Golden Era",
        "year_label": "1500 BCE",
        "location": "Gujarat",
        "category": "dham",
        "rating": 4.7,
        "short_description": "The submerged golden capital of Lord Krishna and the first Jyotirlinga standing proudly on the Arabian coast.",
        "description": (
            "Embark on a profound spiritual pilgrimage along Gujarat's western coastline. Attend Mangla Aarti at the 2,200-year-old Dwarkadhish temple, "
            "take a ferry to sacred Bet Dwarka island, visit Nageshwar Jyotirlinga, and witness the grand evening light & sound show at eternal Somnath temple."
        ),
        "price_inr": 11499,
        "duration_days": 4,
        "difficulty": "Easy",
        "image_emoji": "🐚",
        "image_url": "assets/images/destinations/dwarka.jpg",
        "accent_color": "#f5b400",
        "highlights": "Dwarkadhish Jagat Mandir Mangla Aarti|Ferry Ride to Bet Dwarka Island|Somnath Jyotirlinga Oceanfront Darshan|Nageshwar Temple & Rukmini Devi Shrine",
        "is_featured": False,
    },
    {
        "name": "Puri — Jagannath Dham & Golden Beach",
        "era": "Eastern Kalinga",
        "year_label": "1161 CE",
        "location": "Odisha",
        "category": "dham",
        "rating": 4.8,
        "short_description": "Home of the monumental Jagannath Temple, Blue Flag golden beach, and Konark Sun Temple chariot.",
        "description": (
            "Journey to the eastern jewel of the Char Dham. Experience special darshan at the 12th-century Jagannath temple, marvel at the 24 gigantic carved stone "
            "wheels of the UNESCO Konark Sun Temple, take in ocean breezes at Puri's certified Blue Flag beach, and taste the sacred Mahaprasad cooked in earthen pots."
        ),
        "price_inr": 9999,
        "duration_days": 3,
        "difficulty": "Easy",
        "image_emoji": "🌊",
        "image_url": "assets/images/destinations/puri.jpg",
        "accent_color": "#f5c542",
        "highlights": "Lord Jagannath Temple Guided Darshan|UNESCO Konark Sun Temple Architectural Tour|Puri Blue Flag Beach Sunset Walk|Tasting of Authentic Chhappan Bhog Mahaprasad",
        "is_featured": False,
    },
    {
        "name": "Leh Ladakh — Pangong Tso & High Mountain Passes",
        "era": "Trans-Himalayan Buddhist Era",
        "year_label": "10th Century CE",
        "location": "Ladakh",
        "category": "hill",
        "rating": 4.9,
        "short_description": "Cobalt-blue Pangong Tso lake, Nubra sand dunes with double-humped camels, and Khardung La pass.",
        "description": (
            "Experience India's ultimate high-altitude expedition. Cross Khardung La (one of the world's highest motorable passes at 17,982 ft), "
            "camp beside color-shifting Pangong Tso lake under a million stars, ride Bactrian camels in Nubra Valley's cold desert, and find peace at Thiksey Monastery."
        ),
        "price_inr": 24999,
        "duration_days": 6,
        "difficulty": "Intense",
        "image_emoji": "🏔️",
        "image_url": "assets/images/destinations/ladakh.jpg",
        "accent_color": "#7c4dff",
        "highlights": "Khardung La Pass Crossing at 17,982 ft|Overnight Camping by Color-Shifting Pangong Tso|Nubra Valley Cold Desert Camel Safari|Thiksey & Hemis Ancient Monasteries",
        "is_featured": True,
    },
    {
        "name": "Amritsar — Golden Temple & Wagah Border",
        "era": "Sikh Empire",
        "year_label": "1577 CE",
        "location": "Punjab",
        "category": "heritage",
        "rating": 4.9,
        "short_description": "The spiritual serenity of Harmandir Sahib (Golden Temple), poignant Jallianwala Bagh, and electric Wagah Border ceremony.",
        "description": (
            "Experience unmatched spirituality and patriotic fervor in Punjab. Sit by the holy Sarovar lake as morning Gurbani fills the air, "
            "volunteer in the world's largest community kitchen (Langar) feeding 100,000 daily, pay homage at Jallianwala Bagh, "
            "and cheer at the high-energy Wagah Border Beating Retreat ceremony."
        ),
        "price_inr": 7999,
        "duration_days": 3,
        "difficulty": "Easy",
        "image_emoji": "✨",
        "image_url": "assets/images/destinations/amritsar.jpg",
        "accent_color": "#f5b400",
        "highlights": "Golden Temple Illumination & Palki Sahib Ceremony|Participation in Sacred Community Langar Seva|VIP Seating at Wagah Border Retreat Ceremony|Jallianwala Bagh & Partition Museum Tour",
        "is_featured": False,
    },
]

SAMPLE_ITINERARIES = [
    # Kedarnath
    {"destination_id": 1, "day_number": 1, "title": "Haridwar/Rishikesh to Guptkashi", "description": "Scenic drive along Ganga & Mandakini rivers through Devprayag and Rudraprayag.", "activity_type": "Scenic Drive"},
    {"destination_id": 1, "day_number": 2, "title": "Helicopter or Trek to Kedarnath Peak", "description": "Ascend to Kedarnath at 3,584m. Check-in at VIP camp followed by evening Aarti darshan.", "activity_type": "Trek & Darshan"},
    {"destination_id": 1, "day_number": 3, "title": "Morning Darshan & Descent to Guptkashi", "description": "Witness golden sunrise on snow-clad Kedarnath dome. Afternoon descent back to valley.", "activity_type": "Darshan"},
    {"destination_id": 1, "day_number": 4, "title": "Return Journey to Rishikesh/Haridwar", "description": "Visit Rishikesh Ram Jhula and participate in evening Triveni Ghat Ganga Aarti.", "activity_type": "Departure"},

    # Badrinath
    {"destination_id": 2, "day_number": 1, "title": "Haridwar to Joshimath via Vishnuprayag", "description": "Ascend through dramatic Himalayan river gorges to scenic alpine town of Joshimath.", "activity_type": "Scenic Drive"},
    {"destination_id": 2, "day_number": 2, "title": "Joshimath to Badrinath Dham & Tapt Kund", "description": "Arrive at Badrinath. Holy dip in Tapt Kund thermal springs followed by Badri Vishal darshan.", "activity_type": "Darshan"},
    {"destination_id": 2, "day_number": 3, "title": "Mana Village & Saraswati River Origin", "description": "Tour Mana village, Bhim Pul, Vyas Gufa, and origin of sacred Saraswati river.", "activity_type": "Heritage Tour"},
    {"destination_id": 2, "day_number": 4, "title": "Return Drive with Devprayag Sangam Halt", "description": "Witness confluence of Bhagirathi and Alaknanda creating the holy Ganga river.", "activity_type": "Departure"},

    # Varanasi
    {"destination_id": 3, "day_number": 1, "title": "Arrival & Grand Evening Ganga Aarti", "description": "Check-in at heritage hotel. Sunset wooden boat ride to witness spectacular Dashashwamedh Aarti.", "activity_type": "Aarti Cruise"},
    {"destination_id": 3, "day_number": 2, "title": "Subah-e-Banaras & Kashi Vishwanath Corridor", "description": "Sunrise boat sail along 84 ghats. Special darshan at Kashi Vishwanath and Annapurna temple.", "activity_type": "Darshan & Sail"},
    {"destination_id": 3, "day_number": 3, "title": "Sarnath Excursion & Banarasi Silk Heritage", "description": "Visit Dhamek Stupa at Sarnath where Lord Buddha preached. Explore weavers' colony.", "activity_type": "Cultural Tour"},

    # Taj Mahal Agra
    {"destination_id": 4, "day_number": 1, "title": "Delhi to Agra & Agra Fort Exploration", "description": "Morning expressway transfer. Tour the palatial red sandstone fortress of Emperor Akbar and Shah Jahan.", "activity_type": "Palace Tour"},
    {"destination_id": 4, "day_number": 2, "title": "Sunrise at Taj Mahal & Marble Craftsmanship", "description": "Early morning entry to Taj Mahal. Afternoon workshop visit with 7th-generation Pietra Dura masters.", "activity_type": "Monument Visit"},
    {"destination_id": 4, "day_number": 3, "title": "Fatehpur Sikri Royal City & Return", "description": "Explore the ghost city of Fatehpur Sikri and Buland Darwaza before departure.", "activity_type": "Heritage Tour"},

    # Jaipur
    {"destination_id": 5, "day_number": 1, "title": "Arrival in Pink City & Hawa Mahal", "description": "Welcome garland check-in. Evening photo walk at Hawa Mahal and Johari Bazaar.", "activity_type": "City Walk"},
    {"destination_id": 5, "day_number": 2, "title": "Amber Fort Jeep Safari & Jal Mahal", "description": "Jeep ride up Amber Fort ramparts, Sheesh Mahal mirror palace, and floating Jal Mahal.", "activity_type": "Fort Excursion"},
    {"destination_id": 5, "day_number": 3, "title": "City Palace, Jantar Mantar & Nahargarh Sunset", "description": "Explore royal residence, astronomical instruments, and cliffside sunset views.", "activity_type": "Sightseeing"},
    {"destination_id": 5, "day_number": 4, "title": "Royal Rajasthani Feast & Departure", "description": "Traditional village feast with folk dancers, puppet shows, and departure transfer.", "activity_type": "Cultural Dining"},

    # Kerala
    {"destination_id": 6, "day_number": 1, "title": "Cochin to Munnar Misty Hills", "description": "Drive through Cheeyappara waterfalls to Munnar's rolling green tea plantations.", "activity_type": "Scenic Drive"},
    {"destination_id": 6, "day_number": 2, "title": "Munnar Tea Gardens & Eravikulam National Park", "description": "Spot endangered Nilgiri Tahr and tour an authentic colonial tea manufacturing factory.", "activity_type": "Nature Walk"},
    {"destination_id": 6, "day_number": 3, "title": "Munnar to Alleppey Houseboat Boarding", "description": "Board luxury private houseboat. Glide through palm-fringed lagoons with freshly prepared cuisine.", "activity_type": "Houseboat Cruise"},
    {"destination_id": 6, "day_number": 4, "title": "Village Canoe Ride & Ayurvedic Spa", "description": "Navigate narrow backwater canals by country canoe followed by herbal massage.", "activity_type": "Wellness"},
    {"destination_id": 6, "day_number": 5, "title": "Cochin Fort Tour & Departure", "description": "See historic Chinese fishing nets and Jewish synagogue before flight departure.", "activity_type": "Departure"},
]

SAMPLE_REVIEWS = [
    {"destination_id": 1, "user_name": "Ramesh & Sunita Sharma", "rating": 5, "comment": "The Kedarnath yatra was impeccably organized. The VIP helicopter pass saved hours and our guide took utmost care of elderly parents."},
    {"destination_id": 1, "user_name": "Col. Vikram Malhotra", "rating": 5, "comment": "Breathtaking experience! The evening aarti at 11,000 feet will stay in our hearts forever. Best tour agency in India."},
    {"destination_id": 2, "user_name": "Dr. Ananya Sen", "rating": 5, "comment": "The holy dip at Tapt Kund and visiting Mana — the first village of India — was mesmerizing. Highly recommended!"},
    {"destination_id": 3, "user_name": "Kabir Mehta", "rating": 5, "comment": "Private boat for the Ganga Aarti was pure bliss. No crowded pushes, pure spiritual grandeur with floating diyas."},
    {"destination_id": 4, "user_name": "Sophie & David Miller", "rating": 5, "comment": "Watching sunrise paint the white marble of Taj Mahal pink and gold was magical. Our guide took award-winning photos!"},
    {"destination_id": 5, "user_name": "Priya Nair", "rating": 5, "comment": "Jaipur trip was royal in every sense! Amber fort jeep safari and palace dinner at Chokhi Dhani were unforgettable."},
    {"destination_id": 6, "user_name": "Rahul & Meera Kapoor", "rating": 5, "comment": "The private luxury houseboat in Alleppey was out of a fairy tale. Chef served the tastiest fresh fish and appams."},
    {"destination_id": 7, "user_name": "Aditya Joshi", "rating": 5, "comment": "Hampi's stone chariot and boulder landscapes are mind-blowing. The coracle boat ride on Tungabhadra was so fun!"},
    {"destination_id": 8, "user_name": "Sneha Fernandes", "rating": 5, "comment": "Goa beyond just parties! Fontainhas heritage walk and the catamaran sunset sail were the highlights."},
    {"destination_id": 9, "user_name": "Rohit & Natasha Singhania", "rating": 5, "comment": "Udaipur Lake Palace view at twilight from our private boat was surreal. Truly the most romantic trip in India."},
    {"destination_id": 11, "user_name": "Tanya Bhatia", "rating": 5, "comment": "Gulmarg snow gondola and staying on a cedar houseboat on Dal Lake was a dream come true. 10/10 service!"},
]


CATEGORIES = [
    {"slug": "all", "name": "All Packages", "icon": "🧭", "description": "Explore all standard tour packages across India", "display_order": 1},
    {"slug": "dham", "name": "4 Dham & Spiritual", "icon": "🛕", "description": "Sacred Himalayan temples and holy ghats", "display_order": 2},
    {"slug": "heritage", "name": "Royal Heritage", "icon": "🏰", "description": "Majestic forts, royal palaces, and ancient monuments", "display_order": 3},
    {"slug": "nature", "name": "Scenic Nature", "icon": "🌿", "description": "Emerald backwaters, tea gardens, and lush valleys", "display_order": 4},
    {"slug": "beach", "name": "Coastal & Beaches", "icon": "🏖️", "description": "Golden shores, sunset cruises, and sea breezes", "display_order": 5},
    {"slug": "adventure", "name": "Mountain Adventure", "icon": "🏔️", "description": "Alpine passes, snow valleys, and rugged peaks", "display_order": 6},
]

HERO_BANNERS = [
    {
        "badge_text": "SACRED HIMALAYAN EXPEDITIONS",
        "title": "Sacred Kedarnath",
        "title_highlight": "Dham Yatra.",
        "subtitle": "Glacial Himalayan peaks, VIP priority helicopter darshan, evening aarti against glacial peaks, and spiritual renewal.",
        "image_url": "assets/images/hero/kedarnath.jpg",
        "cta_text": "Explore Kedarnath",
        "cta_link": "/destinations",
        "display_order": 1,
    },
    {
        "badge_text": "GATEWAY TO MOKSHA",
        "title": "Holy Badrinath",
        "title_highlight": "Char Dham.",
        "subtitle": "Sacred Alaknanda riverbanks, Nar-Narayana mountain vistas, natural Tapt Kund springs, and blessed temple darshan.",
        "image_url": "assets/images/hero/badrinath.jpg",
        "cta_text": "Explore Badrinath",
        "cta_link": "/destinations",
        "display_order": 2,
    },
    {
        "badge_text": "ETERNAL KASHI & SACRED GANGA",
        "title": "Mystical Varanasi",
        "title_highlight": "Ghats & Aarti.",
        "subtitle": "Private wooden boat for grand evening Ganga Aarti, Kashi Vishwanath corridor, and eternal riverfront devotion.",
        "image_url": "assets/images/hero/varanasi.jpg",
        "cta_text": "Explore Varanasi",
        "cta_link": "/destinations",
        "display_order": 3,
    },
]

PLATFORM_FEATURES = [
    {"title": "100% Insured Travel", "description": "Comprehensive travel & medical safety coverage included on all tours", "icon_type": "shield", "display_order": 1},
    {"title": "Government Certified Guides", "description": "Knowledgeable local guides who bring history, folklore, and culture to life", "icon_type": "guide", "display_order": 2},
    {"title": "Handpicked Premium Stays", "description": "Verified 4-star & luxury heritage hotels for optimum relaxation", "icon_type": "hotel", "display_order": 3},
    {"title": "Best Rate Guarantee", "description": "Transparent all-inclusive pricing with zero hidden surcharges or surprise fees", "icon_type": "price", "display_order": 4},
    {"title": "Private AC Transfers", "description": "Comfortable sanitized vehicles with courteous professional chauffeurs", "icon_type": "car", "display_order": 5},
    {"title": "24/7 Dedicated Support", "description": "Always available trip coordinators just a WhatsApp or phone call away", "icon_type": "support", "display_order": 6},
]

TESTIMONIALS = [
    {"name": "Ramesh & Sunita Sharma", "city": "Delhi", "quote": "The Kedarnath yatra was impeccably organized. VIP helicopter darshan and senior citizen care exceeded all expectations!", "rating": 5, "tour_name": "Kedarnath Dham Yatra", "display_order": 1},
    {"name": "Priya & Rajesh Nair", "city": "Mumbai", "quote": "Our Kerala houseboat stay in Alleppey was magical. Gourmet fresh meals and lush backwaters made for an unforgettable family vacation.", "rating": 5, "tour_name": "Kerala Backwaters & Munnar", "display_order": 2},
    {"name": "Ankit & Sneha Verma", "city": "Bengaluru", "quote": "Jaipur and Udaipur royal heritage package was top-tier. Amber Fort jeep safari and Lake Pichola boat ride were breathtaking!", "rating": 5, "tour_name": "Royal Rajasthan Heritage", "display_order": 3},
    {"name": "Col. Vikram Malhotra", "city": "Chandigarh", "quote": "From pickup at Delhi airport to Varanasi Ganga Aarti VIP boat, everything ran like clockwork. Truly professional service.", "rating": 5, "tour_name": "Varanasi Ghats & Sarnath", "display_order": 4},
]

FAQS = [
    {"question": "How do I book a tour package with KaalYatri?", "answer": "Simply select your destination, preferred date, and number of travellers, then click 'Find My Trip' to review and reserve your package instantly online.", "category": "booking", "display_order": 1},
    {"question": "What is included in the standard Indian tour packages?", "answer": "All packages include sanitized AC private transfers, premium 4-star hotel/resort accommodations, daily breakfast & dinner, monument/darshan entry assistance, and a dedicated 24/7 trip coordinator.", "category": "inclusions", "display_order": 2},
    {"question": "Can we customize the tour package or add more days?", "answer": "Yes! All our tour itineraries are flexible. Reach out to our specialist via the contact form or call helpline to adjust hotel categories, add excursions, or extend your stay.", "category": "customization", "display_order": 3},
    {"question": "What is your cancellation and reschedule policy?", "answer": "We offer free cancellation up to 15 days before your scheduled departure date, with flexible date rescheduling options available.", "category": "cancellation", "display_order": 4},
    {"question": "Are senior citizen and family discounts available?", "answer": "Yes, we provide specialized family packages, group benefits, and dedicated ground support including porter and wheelchair assistance for seniors.", "category": "pricing", "display_order": 5},
]

GALLERY_IMAGES = [
    {"label": "Taj Mahal, Agra", "url": "assets/images/gallery/taj-mahal.jpg", "location": "Agra, Uttar Pradesh", "display_order": 1},
    {"label": "Kedarnath Peak & Shrine", "url": "assets/images/gallery/kedarnath.jpg", "location": "Uttarakhand", "display_order": 2},
    {"label": "Alleppey Houseboat", "url": "assets/images/gallery/alleppey.jpg", "location": "Alleppey, Kerala", "display_order": 3},
    {"label": "Amber Fort Courtyard", "url": "assets/images/gallery/amber-fort.jpg", "location": "Jaipur, Rajasthan", "display_order": 4},
    {"label": "Dal Lake Shikara", "url": "assets/images/gallery/dal-lake.jpg", "location": "Srinagar, Kashmir", "display_order": 5},
    {"label": "Ganga Aarti Ghats", "url": "assets/images/gallery/ganga-aarti.jpg", "location": "Varanasi, UP", "display_order": 6},
    {"label": "Hampi Stone Chariot", "url": "assets/images/gallery/hampi.jpg", "location": "Hampi, Karnataka", "display_order": 7},
    {"label": "Golden Temple Reflection", "url": "assets/images/gallery/golden-temple.jpg", "location": "Amritsar, Punjab", "display_order": 8},
]


def seed():
    app = create_app()
    with app.app_context():
        # Seeding is only for a brand-new database. It must never replace real content or customer records.
        if Destination.query.count() or Booking.query.count():
            raise SystemExit(
                "This database already contains tours or bookings, so nothing was changed. "
                "seed.py only runs on an empty database created with 'alembic upgrade head'."
            )

        for row in DESTINATIONS:
            db.session.add(Destination(**row))
        db.session.commit()
        print(f"Seeded {len(DESTINATIONS)} tour packages.")

        # Seed itineraries
        for it in SAMPLE_ITINERARIES:
            db.session.add(TourItinerary(**it))
        db.session.commit()
        print(f"Seeded {len(SAMPLE_ITINERARIES)} tour itineraries.")

        # Seed reviews
        for rev in SAMPLE_REVIEWS:
            db.session.add(Review(**rev))
        db.session.commit()
        print(f"Seeded {len(SAMPLE_REVIEWS)} verified traveler reviews.")

        # Seed categories
        existing_categories = {category.slug for category in TourCategory.query.all()}
        for cat in CATEGORIES:
            if cat["slug"] not in existing_categories:
                db.session.add(TourCategory(**cat))
        db.session.commit()
        print(f"Seeded {len(CATEGORIES)} dynamic tour categories.")

        # Seed hero banners
        for b in HERO_BANNERS:
            db.session.add(HeroBanner(**b))
        db.session.commit()
        print(f"Seeded {len(HERO_BANNERS)} dynamic hero banners.")

        # Seed features
        for f in PLATFORM_FEATURES:
            db.session.add(PlatformFeature(**f))
        db.session.commit()
        print(f"Seeded {len(PLATFORM_FEATURES)} dynamic platform features.")

        # Seed testimonials
        for t in TESTIMONIALS:
            db.session.add(Testimonial(**t))
        db.session.commit()
        print(f"Seeded {len(TESTIMONIALS)} dynamic testimonials.")

        # Seed FAQs
        for faq in FAQS:
            db.session.add(Faq(**faq))
        db.session.commit()
        print(f"Seeded {len(FAQS)} dynamic FAQs.")

        # Seed Gallery
        for g in GALLERY_IMAGES:
            db.session.add(GalleryImage(**g))
        db.session.commit()
        print(f"Seeded {len(GALLERY_IMAGES)} dynamic gallery images.")

        # Seed and update comprehensive itineraries and documents from downloaded packages
        try:
            from update_itineraries import main as update_itineraries_main
            print("Applying comprehensive package itineraries & travel documents...")
            update_itineraries_main()
        except Exception as e:
            print(f"Note: Could not run update_itineraries: {e}")

        # Last, because the step above adds more tours.
        regions = {}
        for package in Destination.query.order_by(Destination.id).all():
            location = package.location or "India"
            if location not in regions:
                regions[location] = TravelRegion(
                    name=location, image_url=package.image_url, is_featured=bool(package.is_featured), display_order=len(regions),
                )
                db.session.add(regions[location])
            package.region = regions[location]
        db.session.commit()
        print(f"Seeded {len(regions)} destinations.")


if __name__ == "__main__":
    seed()

