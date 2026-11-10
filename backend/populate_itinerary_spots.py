"""
Populate Itinerary Spots, Timing, Meals, Stay, and Images for all Tour Packages.
KaalYatri Tours - Rich Itinerary Enrichment
"""
from app import create_app
from models import db, TourItinerary

app = create_app()

ENRICHED_ITINERARIES = {
    # -------------------------------------------------------------
    # MADHYA PRADESH (Destination ID: 19)
    # -------------------------------------------------------------
    19: [
        {
            "day_number": 1,
            "title": "Arrival in Ujjain & Holy Mahakaleshwar Darshan",
            "spots": "Mahakaleshwar Jyotirlinga|Grand Mahakal Lok Corridor|Ram Ghat Sacred Kshipra Aarti|Harshiddhi Shaktipeeth",
            "image_url": "assets/images/itineraries/mahakal-lok.jpg",
            "activity_type": "Jyotirlinga & Corridor Walk",
            "timing": "Arrival by 10:00 AM • Evening Aarti 07:00 PM",
            "meals": "Welcome Refreshment & Traditional Malwa Dinner",
            "stay": "Curated Heritage Hotel near Mahakal Corridor",
            "description": "Arrival at holy Ujjain. Check in and proceed for VIP priority Mahakaleshwar Jyotirlinga Darshan. Marvel at the 900-meter majestic Mahakal Lok corridor adorned with 108 grand Shiva pillars, murals, and the sacred lotus pond. Conclude your day attending the peaceful evening Maha Aarti at historic Ram Ghat on the holy Kshipra river."
        },
        {
            "day_number": 2,
            "title": "Bhasma Aarti & Sacred Temples of Ujjain",
            "spots": "Early Morning Bhasma Aarti|Kal Bhairav Temple|Mangalnath Navagraha Temple|Historic Sandipani Ashram",
            "image_url": "assets/images/itineraries/bhasma-aarti.jpg",
            "activity_type": "Sacred Rituals & Astrological Shrines",
            "timing": "Early Morning 04:00 AM – Evening 06:30 PM",
            "meals": "Early Morning Tea, Breakfast & Dinner",
            "stay": "Curated Heritage Hotel near Mahakal Corridor",
            "description": "Experience the divine early morning Bhasma Aarti at Mahakaleshwar with sacred holy ash rituals. Post-breakfast, visit the revered Kal Bhairav Temple where unique rituals have been offered for centuries, the ancient Mangalnath Temple situated on the Tropic of Cancer (astrological center of India), and the sacred Sandipani Ashram where Lord Krishna and Sudama acquired their Vedic education."
        },
        {
            "day_number": 3,
            "title": "Journey to Omkareshwar Jyotirlinga & Narmada Aarti",
            "spots": "Omkareshwar Island Mandir|Mamleshwar Amareshwar Shrine|Narmada River Holy Dip & Ghats|Overnight Narmada Valley Stay",
            "image_url": "assets/images/itineraries/omkareshwar.jpg",
            "activity_type": "Island Pilgrimage & River Aarti",
            "timing": "07:30 AM Transit • 06:00 PM River Aarti",
            "meals": "Breakfast & Traditional Satvik Dinner",
            "stay": "Riverside Heritage Resort near Maheshwar",
            "description": "Scenic morning drive south to the island shrine of Omkareshwar, naturally carved by river Narmada in the shape of the sacred 'Om' symbol. Perform peaceful Omkareshwar Jyotirlinga Darshan, cross the footbridge to visit the 10th-century Mamleshwar Temple, take a holy dip in the serene Narmada waters, and participate in the sacred evening river Aarti before overnight stay near Maheshwar."
        },
        {
            "day_number": 4,
            "title": "Royal Maheshwar Fort & Mandu Heritage Monuments",
            "spots": "Queen Ahilyabai Maheshwar Fort|Ahilya Ghat on Narmada|Mandu Jahaz Mahal (Ship Palace)|Hindola Mahal (Swinging Palace)|Roopmati Pavilion",
            "image_url": "assets/images/itineraries/maheshwar-fort.jpg",
            "activity_type": "Palaces, Forts & Architectural Wonders",
            "timing": "08:30 AM – 06:30 PM Full Day Tour",
            "meals": "Breakfast & Central Indian Thali Dinner",
            "stay": "Premium 4-Star Hotel in Indore",
            "description": "Explore the majestic 18th-century Maheshwar Fort perched high above the Narmada river, walk down the intricately carved stone steps of Ahilya Ghat, and witness local master artisans weaving world-famous Maheshwari silks. In the afternoon, ascend the Vindhya plateau to legendary Mandu to explore the romantic Jahaz Mahal (Ship Palace) floating between two lakes, the acoustic Hindola Mahal, and Rani Roopmati Pavilion before evening transfer to Indore."
        },
        {
            "day_number": 5,
            "title": "Indore Cultural Exploration & Sarafa Night Food Walk",
            "spots": "Khajrana Ganesh Mandir|7-Story Holkar Rajwada Palace|Kanch Mandir (Glass Temple)|Legendary Sarafa Night Street Food Bazaar",
            "image_url": "assets/images/itineraries/sarafa-bazaar.jpg",
            "activity_type": "Culture, Heritage & Culinary Safari",
            "timing": "09:00 AM – 09:30 PM Departure Transfer",
            "meals": "Breakfast & Street Food Culinary Tasting Pass",
            "stay": "Day Room / Late Evening Departure",
            "description": "Unearth Indore's cultural treasures starting with auspicious prayers at the historic Khajrana Ganesh Mandir built by Queen Ahilyabai Holkar. Visit the magnificent 7-story Holkar Rajwada Palace and the intricate mirror-work of Kanch Mandir. Spend the evening indulging in culinary delicacies at Asia's only nighttime jewelry market-turned-street-food hub: Sarafa Bazaar (savoring Bhutte Ka Kees, Garadu, and Malpua) before onward flight or train departure."
        }
    ],

    # -------------------------------------------------------------
    # HAMPI (Destination ID: 7)
    # -------------------------------------------------------------
    7: [
        {
            "day_number": 1,
            "title": "Rugged Treks & Epic Sunsets",
            "spots": "14th-Century Virupaksha Temple|Old Hampi Bazaar|Hemakuta Hill Monolithic Ganeshas|Matanga Hill 360° Sunset Scramble",
            "image_url": "assets/images/itineraries/virupaksha-hampi.jpg",
            "activity_type": "Trek, Boulders & Sunset Walk",
            "timing": "08:30 AM Ruins Walk • 05:00 PM Matanga Sunset",
            "meals": "South Indian Breakfast & Rooftop Dinner",
            "stay": "Eco Nature Resort / Boutique Cottage (Sanapur/Anegundi)",
            "description": "Cross over to the UNESCO World Heritage ruins. Kick off at the towering gopuram of 7th-century Virupaksha Temple, wander through the historic colonnaded Hampi Bazaar, and hike up the boulder-strewn Hemakuta Hill to view monolithic Kadalekalu Ganesha. Gear up in late afternoon for the steep rocky scramble up Matanga Hill for the absolute best 360-degree golden hour panorama over millions of balancing granite boulders."
        },
        {
            "day_number": 2,
            "title": "Icon Ruins & Lake Chill",
            "spots": "Vijaya Vittala Temple & Stone Chariot|Musical Pillars Hall|Lotus Mahal & Elephant Stables|Sanapur Lake Coracle Drift|Riverside Live Jams",
            "image_url": "assets/images/itineraries/stone-chariot.jpg",
            "activity_type": "Heritage Wonders & Coracle Sailing",
            "timing": "07:00 AM Vittala Temple • 03:30 PM Lake Chill",
            "meals": "Breakfast & Bohemian Riverside Feast",
            "stay": "Eco Nature Resort / Boutique Cottage (Sanapur/Anegundi)",
            "description": "Early morning visit to the world-famous Vijaya Vittala Temple to capture iconic photos by the Stone Chariot and experience resonant musical pillars before crowds arrive. Midday architectural speed-run through the Indo-Islamic Lotus Mahal, Elephant Stables, and royal stepwells. In the afternoon, head to pristine Sanapur Lake to drift on circular bamboo coracle boats between granite cliffs, followed by evening riverside cafe hopping with live acoustic jams under the stars."
        },
        {
            "day_number": 3,
            "title": "Sunrise Peaks & Two-Wheeled Exploration",
            "spots": "Anjanadri Hill (Monkey Temple 570+ Steps)|Scenic Anegundi Village Moped Cruise|Banana & Coconut Groves|Hidden Garden Cafe",
            "image_url": "assets/images/itineraries/sanapur-lake.jpg",
            "activity_type": "Sunrise Trek & Country Moped Cruise",
            "timing": "Dawn 05:00 AM Climb • Departure 04:00 PM",
            "meals": "Early Morning Energy Snack & Garden Cafe Lunch",
            "stay": "Departure Day",
            "description": "Conquer 570+ stone steps before dawn up Anjanadri Hill (the mythical birthplace of Lord Hanuman) to watch the golden sun rise over boundless emerald paddy fields and boulder ridges. Rent mopeds to cruise the scenic winding lanes of ancient Anegundi amidst coconut plantations. Enjoy a relaxed late lunch at a hidden garden cafe before transfer to Hospet railway station or airport."
        }
    ],

    # -------------------------------------------------------------
    # DWARKA & SOMNATH (Destination ID: 12)
    # -------------------------------------------------------------
    12: [
        {
            "day_number": 1,
            "title": "Departure from Mumbai along Western Coastline",
            "spots": "Mumbai Rail Terminus|Overnight Coastal Rail Route|Arabian Sea Railway Line",
            "image_url": "assets/images/itineraries/western-railway.jpg",
            "activity_type": "Scenic Overnight Train Transit",
            "timing": "10:30 PM Departure from Mumbai",
            "meals": "Dinner & Overnight Train Refreshment",
            "stay": "Overnight AC 3-Tier / 2-Tier Train Coach",
            "description": "Board the Saurashtra Mail (22945) or Okha SF Express (22969) from Mumbai. Relax and enjoy the overnight journey across the Western coastal corridor into the historic peninsula of Saurashtra."
        },
        {
            "day_number": 2,
            "title": "Dwarka Sacred Circuit & Gomti Ghat",
            "spots": "Sudama Setu Suspension Bridge|Holy Gomti River Ghats|Dwarkadhish Jagat Mandir|Sacred Dhvajaji Flag-Changing Ceremony",
            "image_url": "assets/images/itineraries/dwarkadhish.jpg",
            "activity_type": "Temple Darshan, River Walk & Maha Aarti",
            "timing": "10:00 AM Arrival • 07:30 PM Evening Aarti",
            "meals": "Traditional Gujarati Thali Breakfast & Dinner",
            "stay": "Verified Hotel near Dwarkadhish Mandir",
            "description": "Arrive at Dwarka railway station and check into your hotel. Walk across the scenic Sudama Setu suspension bridge over the sacred Gomti River and explore the 56 steps of Gomti Ghat. In the evening, proceed to the 2,500-year-old Dwarkadhish Jagat Mandir to attend the grand evening Aarti and witness the revered 52-yard Dhvajaji flag-changing ceremony."
        },
        {
            "day_number": 3,
            "title": "Bet Dwarka & Transit to Somnath Jyotirlinga",
            "spots": "Rukmini Devi Temple|Nageshwar Jyotirlinga|Okha Ferry to Bet Dwarka Island|Somnath Jyotirlinga Oceanfront Aarti|Sound & Light Show",
            "image_url": "assets/images/itineraries/somnath-temple.jpg",
            "activity_type": "Jyotirlinga Darshan & Oceanfront Spectacle",
            "timing": "07:00 AM – 08:30 PM Full Day Transit",
            "meals": "Breakfast & Kathiyawadi Dinner",
            "stay": "Oceanfront Hotel / Temple Trust Stay in Somnath",
            "description": "Morning excursion to Rukmini Devi Temple, Nageshwar Jyotirlinga (one of the 12 sacred Jyotirlingas), and a scenic sea ferry from Okha jetty to Bet Dwarka island. Afternoon private 5-hour drive via Porbandar to Somnath. Arrive in time for the golden hour oceanfront Darshan at Somnath Jyotirlinga, followed by the legendary laser Sound & Light show narrated by Amitabh Bachchan against crashing Arabian Sea waves."
        },
        {
            "day_number": 4,
            "title": "Coastal Shrines & Girnar Ropeway Ascend",
            "spots": "Triveni Sangam Holy Confluence|Bhalka Tirth Sacred Spot|Asia's Longest Girnar Ropeway|Ambaji Peak Valley Views",
            "image_url": "assets/images/itineraries/girnar-ropeway.jpg",
            "activity_type": "Sacred Confluence & High Mountain Ropeway",
            "timing": "07:30 AM Shrines • 02:00 PM Girnar Ropeway",
            "meals": "Breakfast & Authentic Junagadhi Dinner",
            "stay": "Comfort Hotel near Girnar Taleti (Junagadh)",
            "description": "Visit the serene Triveni Sangam (confluence of Hiran, Kapila, and Saraswati rivers) and historically significant Bhalka Tirth where Lord Krishna rested. Transit 2 hours to Junagadh. Ride Asia's longest and most technologically advanced passenger ropeway at Mount Girnar, soaring over deep gorges in 10 minutes to reach Ambaji Temple peak with breathtaking panoramic vistas."
        },
        {
            "day_number": 5,
            "title": "Junagadh Heritage Footprints & Return Journey",
            "spots": "Indo-Islamic-Gothic Mahabat Maqbara|Uparkot Ancient Rock Fortress|Buddhist Caves & Navghan Kuvo|Return Express Train",
            "image_url": "assets/images/itineraries/mahabat-maqbara.jpg",
            "activity_type": "Architectural Exploration & Departure",
            "timing": "08:30 AM – 02:30 PM Station Transfer",
            "meals": "Breakfast & Packed Travel Delicacies",
            "stay": "Overnight Return Journey to Mumbai",
            "description": "Unearth Junagadh's architectural marvels: the mesmerizing Mahabat Maqbara with its spiraling minarets blending Indo-Islamic and French-Gothic styles, followed by the 2,300-year-old Uparkot Fort, Buddhist rock-cut caves, and the ancient Navghan stepwell. Board your return superfast express train to conclude the sacred Saurashtra circuit."
        }
    ],

    # -------------------------------------------------------------
    # MANALI & ROHTANG / HIMACHAL (Destination ID: 10)
    # -------------------------------------------------------------
    10: [
        {
            "day_number": 1,
            "title": "Arrival in Shimla via Himalayan Foothills",
            "spots": "Historic Mall Road|The Ridge Golden Hour|Christ Church Neo-Gothic Silhouette|Lakkar Bazaar Wooden Crafts",
            "image_url": "assets/images/itineraries/shimla-ridge.jpg",
            "activity_type": "Heritage Ridge Walk & Sunset",
            "timing": "Arrival by 03:00 PM • Evening Promenade",
            "meals": "Himachali Welcome Tea & Buffet Dinner",
            "stay": "Colonial Heritage Hotel in Shimla",
            "description": "Scenic drive from Chandigarh/Delhi ascending the dramatic lower Himalayan pine ridges. Spend golden hour walking the historic vehicle-free Mall Road and The Ridge, capturing stunning photos of Christ Church silhouetted against twilight alpine skies."
        },
        {
            "day_number": 2,
            "title": "Shimla Architectural Heritage & Kufri Mountain Vistas",
            "spots": "Sprawling Viceregal Lodge (IIAS)|Kufri Snow-Capped Mountain Vistas|Himalayan Nature Park|Dense Cedar Valleys",
            "image_url": "assets/images/itineraries/kufri-peaks.jpg",
            "activity_type": "Colonial Heritage Tour & Alpine Vistas",
            "timing": "09:00 AM – 05:30 PM Excursion",
            "meals": "Breakfast & Multi-Cuisine Dinner",
            "stay": "Colonial Heritage Hotel in Shimla",
            "description": "Wander through the magnificent Victorian-Renaissance architecture of the historic Viceregal Lodge, where monumental chapters of Indian history were signed. In the afternoon, head up to Kufri for wide-angle views of high snow-clad peaks, pine forest walking trails, and yak rides."
        },
        {
            "day_number": 3,
            "title": "Scenic River Ascent to Manali via Kullu Valley",
            "spots": "Pandoh Dam Hydro Engineering Halt|Rushing Beas River Gorges|Aut Tunnel Valley Transition|Kullu Shawl Weaver Looms",
            "image_url": "assets/images/itineraries/kullu-valley.jpg",
            "activity_type": "Trans-Himalayan Scenic River Drive",
            "timing": "07:30 AM – 04:30 PM Scenic Drive",
            "meals": "Breakfast, Roadside Dhaba Halt & Dinner",
            "stay": "Riverside Apple Orchard Resort in Manali",
            "description": "Embark on a picturesque 7 to 8 hour mountain drive tracking the turquoise Beas River. Stop at the massive Pandoh Dam, pass through the mountain tunnels, and visit traditional Kullu handloom cooperatives before checking into your riverside resort in Manali."
        },
        {
            "day_number": 4,
            "title": "Hadimba Ancient Cedar Woods & Old Manali Bohemian Cafes",
            "spots": "16th-Century Wooden Hadimba Devi Temple|Ancient Dhungri Cedar Forest|Vashisht Sulfur Hot Springs|Old Manali Riverside Cafes",
            "image_url": "assets/images/itineraries/hadimba-temple.jpg",
            "activity_type": "Cedar Forest Walk & Bohemian Cafe Culture",
            "timing": "09:00 AM – Evening Cafe Crawl",
            "meals": "Breakfast & Riverside Cafe Dining",
            "stay": "Riverside Apple Orchard Resort in Manali",
            "description": "Step into the dense pine canopy surrounding the 1553 CE four-tiered pagoda-style Hadimba Temple. Bathe in natural sulfur hot springs at Vashisht, then explore the lively cobblestone alleys of Old Manali with its art cafes, live folk music, and artisan bakeries."
        },
        {
            "day_number": 5,
            "title": "Atal Tunnel Marvel & Raw Sissu Valley (Lahaul)",
            "spots": "Engineering Wonder Atal Tunnel (9.02 KM)|Raw High-Altitude Lahaul Valley|Sissu Glacial Waterfall|Solang Valley Alpine Panorama",
            "image_url": "assets/images/itineraries/atal-tunnel-sissu.jpg",
            "activity_type": "High Mountain Tunnel & Glacier Waterfalls",
            "timing": "08:00 AM – 05:00 PM High Altitude Tour",
            "meals": "Breakfast, Lahauli Lunch & Dinner",
            "stay": "Riverside Apple Orchard Resort in Manali",
            "description": "Cross through the 9.02-kilometer Atal Tunnel beneath Rohtang Pass, witnessing an instant shift from lush green Kullu valleys to the rugged cold-desert canyons of Lahaul. Stand beneath the immense Sissu waterfall and explore Solang Valley before returning to Manali."
        },
        {
            "day_number": 6,
            "title": "Kullu White-Water Rafting & Departure",
            "spots": "Beas River White-Water Rafting (Grade III)|Paragliding Launch Deck|Descent to Chandigarh / Delhi",
            "image_url": "assets/images/itineraries/beas-rafting.jpg",
            "activity_type": "River Rafting Action & Departure Transit",
            "timing": "08:30 AM Rafting • Return Transit",
            "meals": "Breakfast & Travel Snacks",
            "stay": "Departure Day",
            "description": "Add an adrenaline rush with white-water river rafting along the rapids of the Beas River in Kullu. Descend through the Himalayan foothills to Chandigarh or Delhi to conclude your scenic mountain escape."
        }
    ],

    # -------------------------------------------------------------
    # UDAIPUR (Destination ID: 9)
    # -------------------------------------------------------------
    9: [
        {
            "day_number": 1,
            "title": "Arrival & Sunset Boat Ride on Lake Pichola",
            "spots": "Lake Pichola Sunset Boat Cruise|Floating Taj Lake Palace|Jag Mandir Island Palace Pavilions|Ambrai Ghat Twilight View",
            "image_url": "assets/images/itineraries/lake-pichola.jpg",
            "activity_type": "Lake Cruise & Twilight Heritage",
            "timing": "01:00 PM Check-In • 05:30 PM Sunset Boat Sail",
            "meals": "Welcome Royal Drink & Mewari Feast",
            "stay": "Lakeside Heritage Haveli overlooking Lake Pichola",
            "description": "Arrive in the 'City of Lakes' and check into your lake-facing haveli. Board a private sunset cruise across the shimmering waters of Lake Pichola, gliding past the floating Lake Palace and docking at Jag Mandir island palace for tea as dusk paints the Aravalli hills in rose and gold."
        },
        {
            "day_number": 2,
            "title": "Royal City Palace, Jagdish Temple & Saheliyon Ki Bari",
            "spots": "Udaipur City Palace Mirrored Courtyards|Crystal Gallery|17th-Century Jagdish Temple|Saheliyon Ki Bari Lotus Fountains",
            "image_url": "assets/images/itineraries/city-palace-udaipur.jpg",
            "activity_type": "Palace Guided Tour & Royal Gardens Walk",
            "timing": "09:00 AM – 05:00 PM Full Day Tour",
            "meals": "Breakfast & Royal Courtyard Dinner",
            "stay": "Lakeside Heritage Haveli overlooking Lake Pichola",
            "description": "Explore Rajasthan's largest palace complex at Udaipur City Palace, walking through mirrored chambers, peacock courtyards (Mor Chowk), and royal armories. Visit the active 1651 CE Jagdish Temple with its intricate stone pillars, and walk through the tranquil lotus pools and marble elephant fountains of Saheliyon Ki Bari."
        },
        {
            "day_number": 3,
            "title": "Ranakpur Jain Marble Marvel & Monsoon Palace Sunset",
            "spots": "Ranakpur Jain Temple (1,444 Carved Pillars)|Sajjangarh Monsoon Palace High Perch|Panoramic Lake Pichola & Fateh Sagar Views",
            "image_url": "assets/images/itineraries/monsoon-palace.jpg",
            "activity_type": "Architectural Masterpiece & High Peak Sunset",
            "timing": "08:30 AM Ranakpur • 05:00 PM Monsoon Palace",
            "meals": "Breakfast, Jain Thali Lunch & Dinner",
            "stay": "Lakeside Heritage Haveli overlooking Lake Pichola",
            "description": "Excursion into the serene Aravalli valleys to marvel at the 15th-century Ranakpur Jain Temple, boasting 1,444 uniquely carved marble pillars where no two are alike. In the late afternoon, drive up the hairpin mountain roads to the Monsoon Palace (Sajjangarh) perched 3,100 ft high for an unforgettable sunset over all of Udaipur's lakes."
        },
        {
            "day_number": 4,
            "title": "Dharohar Folk Dance & Old Bazaar Departure",
            "spots": "Bagore Ki Haveli Dharohar Dance|Hathi Pol Miniature Painting Market|Bada Bazaar Silver Souvenirs|Airport Transfer",
            "image_url": "assets/images/itineraries/dharohar-dance.jpg",
            "activity_type": "Cultural Performance & Souvenir Shopping",
            "timing": "09:30 AM Bazaars • Afternoon Departure",
            "meals": "Breakfast & Lakeside Farewell Brunch",
            "stay": "Departure Day",
            "description": "Experience Rajasthan's vibrant folklore with puppet shows and Chari dance at Bagore Ki Haveli. Shop for authentic stone miniature paintings, Pichwai artwork, and silver jewelry in old heritage bazaars before your transfer to Udaipur Airport."
        }
    ],

    # -------------------------------------------------------------
    # CHAR DHAM YATRA 2026 (Destination ID: 17)
    # -------------------------------------------------------------
    17: [
        {
            "day_number": 1,
            "title": "Haridwar / Rishikesh to Barkot (180 KM | 7–8 Hrs)",
            "spots": "Mussoorie Hill Bypass|Kempty Falls Scenic Halt|Yamuna River Valley Entry|Barkot Himalayan Camp",
            "image_url": "assets/images/itineraries/yamuna-valley.jpg",
            "activity_type": "Scenic Mountain Ascent",
            "timing": "06:00 AM Departure • 05:00 PM Arrival",
            "meals": "Breakfast & Himalayan Camp Dinner",
            "stay": "Deluxe Alpine Camp / Hotel in Barkot",
            "description": "Early morning departure from Haridwar/Rishikesh. Drive along the foothills past Mussoorie and Kempty Falls into the serene Yamuna river valley to arrive in Barkot. Acclimatize and prepare for the sacred Yamunotri trek."
        },
        {
            "day_number": 2,
            "title": "Barkot to Sacred Yamunotri Dham & Return (45 KM + 6 KM Trek)",
            "spots": "Janki Chatti Base Camp|6 KM Holy Yamuna Trek|Surya Kund Thermal Hot Springs|Divya Shila & Yamunotri Temple",
            "image_url": "assets/images/itineraries/yamunotri-dham.jpg",
            "activity_type": "Alpine Pilgrim Trek & Holy Springs",
            "timing": "05:30 AM – 06:00 PM Full Day Trek",
            "meals": "Breakfast & Satvik Pilgrim Dinner",
            "stay": "Deluxe Alpine Camp / Hotel in Barkot",
            "description": "Drive to Janki Chatti and commence the 6 KM scenic trek along the rushing Yamuna. Bathe in natural sulfur thermal waters at Surya Kund, cook rice offerings in muslin cloth, offer prayers at Divya Shila, and receive blessings inside the sacred Yamunotri Temple before returning to Barkot."
        },
        {
            "day_number": 3,
            "title": "Barkot to Uttarkashi along Bhagirathi River (100 KM | 4–5 Hrs)",
            "spots": "Bhagirathi River Mountain Valley|Ancient Kashi Vishwanath Temple|26-Foot Sacred Copper Trident (Trishul)|Shakti Mandir",
            "image_url": "assets/images/itineraries/uttarkashi-trishul.jpg",
            "activity_type": "Valley Transit & Ancient Shiva Shrines",
            "timing": "08:00 AM Transit • 04:30 PM Temple Visit",
            "meals": "Breakfast & Traditional Garhwali Dinner",
            "stay": "Verified Hotel in Uttarkashi",
            "description": "Scenic drive into Uttarkashi along the emerald Bhagirathi River. Check into your hotel and visit the ancient Kashi Vishwanath Temple, featuring the miraculous 26-foot copper Shakti Trishul that vibrates with acoustic resonance, and the revered Annapurna shrine."
        },
        {
            "day_number": 4,
            "title": "Uttarkashi to Gangotri Dham & Return (100 KM One Side | 4–5 Hrs)",
            "spots": "Picturesque Harsil Valley & Apple Orchards|Gangotri Dham Temple at 3,100m|Bhagirath Shila|Submerged Natural Rock Shivling",
            "image_url": "assets/images/itineraries/gangotri-dham.jpg",
            "activity_type": "High Altitude Glacier Shrine Darshan",
            "timing": "06:00 AM – 06:30 PM High Altitude Excursion",
            "meals": "Breakfast & Warm Evening Dinner",
            "stay": "Verified Hotel in Uttarkashi",
            "description": "Drive through the postcard-perfect alpine landscapes of Harsil Valley surrounded by deodar trees and apple orchards to reach Gangotri Dham at 3,100m. Take a holy dip in the icy Bhagirathi, attend puja at Gangotri Temple, and view the submerged rock Shivling where Lord Shiva held Ganga in his locks."
        },
        {
            "day_number": 5,
            "title": "Uttarkashi to Guptkashi / Sitapur (220 KM | 8–9 Hrs)",
            "spots": "Tehri Dam High Reservoir Vistas|Mandakini River Valley Entry|Biometric Registration Center|Guptkashi Ancient Vishwanath Mandir",
            "image_url": "assets/images/itineraries/tehri-dam.jpg",
            "activity_type": "Trans-Himalayan Valley Transit",
            "timing": "06:30 AM Departure • 05:30 PM Base Camp Arrival",
            "meals": "Breakfast & High-Energy Pilgrim Dinner",
            "stay": "Comfort Lodge in Guptkashi / Sitapur",
            "description": "Long mountain transit descending past the massive turquoise reservoir of Tehri Dam and climbing into the sacred Mandakini river valley. Complete biometric Yatra token formalities in Sitapur and visit the historic Guptkashi Vishwanath temple and Manikarnika Kund."
        },
        {
            "day_number": 6,
            "title": "Guptkashi / Sonprayag to Holy Kedarnath Temple (30 KM + 16 KM Trek)",
            "spots": "Sonprayag Sangam & Gaurikund|16-18 KM Kedarnath Trek / Heli Shuttle|Kedarnath Peak Glacial Panorama|Evening Maha Aarti at 3,584m",
            "image_url": "assets/images/itineraries/kedarnath-peak.jpg",
            "activity_type": "Sacred Peak Trek & Glacial Aarti",
            "timing": "04:30 AM Early Start • 06:30 PM Evening Aarti",
            "meals": "Breakfast & Hot Satvik Camp Dinner",
            "stay": "VIP Camp / Cottage near Kedarnath Temple Complex",
            "description": "Transfer to Gaurikund and ascend the 16-18 KM high-altitude trek (or helicopter shuttle) to Kedarnath at 3,584m. Stand before the grand 8th-century stone temple standing tall against glacier peaks, and immerse in the divine evening Maha Aarti as conch shells and sacred chants reverberate against the Himalayas."
        },
        {
            "day_number": 7,
            "title": "Kedarnath Morning Darshan & Transit to Badrinath (230 KM | 10–11 Hrs)",
            "spots": "Golden Dawn Darshan on Kedarnath Dome|Descent to Valley|Chopta Alpine Meadows (Mini Switzerland)|Joshimath Gateway",
            "image_url": "assets/images/itineraries/chopta-badrinath.jpg",
            "activity_type": "Dawn Darshan & Mountain Highway Transit",
            "timing": "05:30 AM Darshan • 08:00 PM Badrinath Check-In",
            "meals": "Breakfast & Warm Mountain Dinner",
            "stay": "Hotel near Badrinath Temple Complex",
            "description": "Witness golden morning sunlight illuminating the Kedarnath glacial peaks during early morning Shubhkamna Darshan. Descend to the valley base and drive through the breathtaking alpine meadows of Chopta and scenic Joshimath to reach the premier Char Dham shrine of Badrinath."
        },
        {
            "day_number": 8,
            "title": "Badrinath Darshan, Mana Village & Rudraprayag (160 KM | 6–7 Hrs)",
            "spots": "Tapt Kund Natural Sulfur Holy Bath|Badri Vishal Temple Darshan|Mana 'First Indian Village' on Border|Bhim Pul & Vyas Gufa",
            "image_url": "assets/images/itineraries/badrinath-mana.jpg",
            "activity_type": "Thermal Dip, Darshan & Border Exploration",
            "timing": "06:00 AM – 06:00 PM Darshan & Transit",
            "meals": "Breakfast & Traditional Dinner",
            "stay": "Riverside Hotel in Rudraprayag",
            "description": "Take a cleansing dip in the natural thermal springs of Tapt Kund before attending Badri Vishal darshan. Tour Mana — celebrated as the 'First Village of India' on the Indo-Tibetan border, walk across the colossal stone rock bridge of Bhim Pul, and visit Vyas Gufa where Mahabharata was penned. Afternoon drive to Rudraprayag."
        },
        {
            "day_number": 9,
            "title": "Rudraprayag to Rishikesh & Haridwar Departure (160–180 KM | 6–7 Hrs)",
            "spots": "Devprayag Holy Sangam (Confluence of Alaknanda & Bhagirathi)|Birthplace of Holy Ganga|Rishikesh Ram Jhula|Triveni Ghat Evening Aarti",
            "image_url": "assets/images/itineraries/devprayag-sangam.jpg",
            "activity_type": "River Confluence & Sacred Farewell Aarti",
            "timing": "08:00 AM Departure • Evening Train/Flight",
            "meals": "Breakfast & Farewell Refreshment",
            "stay": "Departure Day",
            "description": "Descend along the river valley with a pivotal stop at Devprayag to witness the sacred confluence where the Bhagirathi and Alaknanda rivers unite to form the holy Ganga. Conclude the life-transforming Char Dham Yatra in Rishikesh with blessings at Triveni Ghat Aarti before departure."
        }
    ],

    # -------------------------------------------------------------
    # GRAND RAJASTHAN 10-DAY ROYAL CIRCUIT (Destination ID: 18)
    # -------------------------------------------------------------
    18: [
        {
            "day_number": 1,
            "title": "Jaipur Arrival & Old City Bazaars",
            "spots": "Hawa Mahal (Palace of Winds)|Johari & Bapu Bazaars|Block-Printed Textiles|Heritage Haveli Welcome",
            "image_url": "assets/images/itineraries/hawa-mahal.jpg",
            "activity_type": "Pink City Welcome & Bazaars",
            "timing": "12:00 PM Check-In • 04:30 PM Bazaars",
            "meals": "Welcome Drink & Traditional Rajasthani Dinner",
            "stay": "Heritage Haveli in Jaipur City Center",
            "description": "Arrive in the Pink City of Jaipur and check into your heritage haveli. Spend the late afternoon admiring the 953 honeycombed jharokhas of Hawa Mahal, and explore vibrant Johari Bazaar for semi-precious jewelry and handcrafted textiles."
        },
        {
            "day_number": 2,
            "title": "Jaipur Fortresses & Astronomical Wonders",
            "spots": "Amber Fort Jeep Safari|Sheesh Mahal (Mirror Palace)|City Palace Museum|Jantar Mantar|Nahargarh Fort Sunset",
            "image_url": "assets/images/itineraries/amber-fort-jeep.jpg",
            "activity_type": "Fortresses, Mirrors & High Citadels",
            "timing": "08:00 AM – 06:30 PM Full Day Tour",
            "meals": "Breakfast & Chokhi Dhani Royal Dinner",
            "stay": "Heritage Haveli in Jaipur City Center",
            "description": "Ride up the steep ramparts of Amber Fort by open-top jeep, marvel at the glittering mirror-work of Sheesh Mahal, tour the royal galleries of City Palace, and view the world's largest stone sundial at UNESCO Jantar Mantar before sunset over the entire city basin from Nahargarh Fort."
        },
        {
            "day_number": 3,
            "title": "Bikaner: Desert Gateway, Junagarh & Havelis",
            "spots": "Scenic Thar Desert Drive|Junagarh Fort Gold-Leaf Interiors|Red Sandstone Ramparts|Old Town Havelis & Bikaneri Bhujia",
            "image_url": "assets/images/itineraries/kullu-valley.jpg",
            "activity_type": "Desert Citadel & Old Town Lanes",
            "timing": "07:00 AM – 06:00 PM Transit & Fort Tour",
            "meals": "Breakfast & Desert Resort Dinner",
            "stay": "Authentic Desert Resort / Heritage Property in Bikaner",
            "description": "Drive northwest into the desert gateway of Bikaner. Visit the impregnable Junagarh Fort featuring perfectly preserved gold-leaf murals and glass inlay palaces. Take a cycle rickshaw through the old city to see red sandstone merchant havelis and taste hot fresh Bikaneri Bhujia."
        },
        {
            "day_number": 4,
            "title": "Deshnoke Karni Mata Temple & Pushkar Holy Lake",
            "spots": "Deshnoke Karni Mata Temple|Pushkar Lake 52 Sacred Bathing Ghats|Evening Chants & Bell Rituals",
            "image_url": "assets/images/itineraries/pushkar-ghats.jpg",
            "activity_type": "Sacred Sites & Holy Ghats Walk",
            "timing": "08:30 AM – 06:30 PM",
            "meals": "Breakfast & Satvik Rajasthani Feast",
            "stay": "Heritage Haveli / Garden Resort in Pushkar",
            "description": "Detour to the famous 600-year-old Karni Mata Temple in Deshnoke, revered for its sacred white rats. Drive south to the spiritual oasis of Pushkar. Spend the peaceful evening walking along the 52 sacred bathing ghats surrounding Pushkar Lake as temple bells and evening Aarti echo across the water."
        },
        {
            "day_number": 5,
            "title": "Pushkar Brahma Temple & Jodhpur Royal Palaces",
            "spots": "Rare Lord Brahma Temple|Drive into Marwar Region|Grand Umaid Bhawan Palace|Royal Vintage Car Museum",
            "image_url": "assets/images/itineraries/mehrangarh-fort.jpg",
            "activity_type": "Creator God Shrine & Royal Palaces",
            "timing": "08:00 AM – 06:00 PM",
            "meals": "Breakfast & Royal Marwari Dinner",
            "stay": "Heritage Hotel in Jodhpur",
            "description": "Visit one of the world's few temples dedicated to Lord Brahma in Pushkar. Drive west into the heart of Marwar to arrive in Jodhpur. Tour the colossal golden sandstone Umaid Bhawan Palace and its museum showcasing the private royal family collection of vintage Rolls-Royce cars."
        },
        {
            "day_number": 6,
            "title": "Jodhpur: Geometric Stepwells & Indigo Blue City",
            "spots": "Toorji Ka Jhalra 18th-Century Stepwell|Clock Tower Sadar Spice Market|Navchokiya Indigo Blue Houses Photo Walk",
            "image_url": "assets/images/itineraries/jodhpur-blue-city.jpg",
            "activity_type": "Geometric Architecture & Blue City Walk",
            "timing": "09:00 AM – 06:00 PM",
            "meals": "Breakfast & Rooftop Fort-View Dinner",
            "stay": "Heritage Hotel in Jodhpur",
            "description": "Marvel at the sharp subterranean symmetry of Toorji Ka Jhalra stepwell, wander through the fragrant spice and tea stalls around the central Clock Tower market, and photograph the iconic maze of indigo-blue painted houses in the historic Navchokiya quarter."
        },
        {
            "day_number": 7,
            "title": "Mehrangarh Mighty Fortress & Jaswant Thada",
            "spots": "Mehrangarh Fort Sheer Cliffs & Cannons|Royal Palanquin & Miniature Galleries|Jaswant Thada White Marble Cenotaph",
            "image_url": "assets/images/itineraries/mehrangarh-fort.jpg",
            "activity_type": "High Fortress Guided Walk",
            "timing": "08:30 AM – 03:30 PM",
            "meals": "Breakfast & Marwari Thali Dinner",
            "stay": "Heritage Hotel in Jodhpur",
            "description": "Ascend the imposing Mehrangarh Fort towering 400 feet above the skyline. Walk through the Phool Mahal, Sheesh Mahal, and expansive battlements with antique cannons overlooking the Blue City. Walk down to the peaceful lakeside marble cenotaph of Jaswant Thada."
        },
        {
            "day_number": 8,
            "title": "Jodhpur to Udaipur via Ranakpur & Lake Pichola Cruise",
            "spots": "Aravalli Mountain Pass Drive|Ranakpur 1,444 Carved Jain Marble Pillars|Lake Pichola Sunset Boat Cruise|Jag Mandir Island",
            "image_url": "assets/images/itineraries/lake-pichola.jpg",
            "activity_type": "Scenic Mountain Transit & Sunset Sail",
            "timing": "07:30 AM – 06:30 PM",
            "meals": "Breakfast, Ranakpur Lunch & Lakeside Dinner",
            "stay": "Lakeside Heritage Haveli in Udaipur",
            "description": "Scenic drive south into the Aravalli hills, halting to explore the architectural wonder of Ranakpur Jain Temple. Continue to romantic Udaipur and board a golden sunset boat cruise on Lake Pichola past the floating Taj Lake Palace."
        },
        {
            "day_number": 9,
            "title": "Udaipur: City Palace, Jagdish Temple & Monsoon Palace",
            "spots": "Udaipur City Palace Complex|17th-Century Jagdish Temple|Saheliyon Ki Bari Fountains|Monsoon Palace Sajjangarh Sunset",
            "image_url": "assets/images/itineraries/city-palace-udaipur.jpg",
            "activity_type": "Royal Palaces, Shrines & Hilltop Panoramas",
            "timing": "09:00 AM – 06:30 PM",
            "meals": "Breakfast & Mewari Royal Banquet",
            "stay": "Lakeside Heritage Haveli in Udaipur",
            "description": "Dedicate the morning to exploring Udaipur's massive City Palace overlooking Lake Pichola. Visit the active Jagdish Temple and the ornate marble fountains of Saheliyon Ki Bari, followed by a panoramic sunset from the hilltop Monsoon Palace (Sajjangarh)."
        },
        {
            "day_number": 10,
            "title": "Lakeside Farewell & Onward Departure",
            "spots": "Lakeside Breakfast|Mewari Miniature Paintings|Silver & Textile Souvenirs|Udaipur Airport Transfer",
            "image_url": "assets/images/itineraries/dharohar-dance.jpg",
            "activity_type": "Souvenir Shopping & Departure Transfer",
            "timing": "09:30 AM – Afternoon Departure",
            "meals": "Breakfast & Farewell Refreshment",
            "stay": "Departure Day",
            "description": "Enjoy a relaxed breakfast beside the shimmering lake. Pick up final authentic souvenirs—Mewari miniature paintings, silver trinkets, or Bandhani fabrics—before your transfer to Udaipur Airport or railway station."
        }
    ],

    # -------------------------------------------------------------
    # SPITI VALLEY (Destination ID: 20)
    # -------------------------------------------------------------
    20: [
        {
            "day_number": 1,
            "title": "Ascent to Shimla Foothills",
            "spots": "Chandigarh / Delhi Foothills Transit|Pine Forest Mountain Ridges|Altitude Acclimatization",
            "image_url": "assets/images/itineraries/shimla-ridge.jpg",
            "activity_type": "Foothills Ascent & Acclimatization",
            "timing": "07:00 AM Departure • 03:00 PM Arrival",
            "meals": "Breakfast & Welcome Mountain Dinner",
            "stay": "Comfort Alpine Hotel in Shimla",
            "description": "Drive up from Chandigarh or Delhi into the lower Himalayas. Acclimatize to the altitude and catch dusk views over the cedar valley ridges."
        },
        {
            "day_number": 2,
            "title": "Shimla to Chitkul — The Last Indian Village (Kinnaur)",
            "spots": "Rushing Baspa River Gorge|Chitkul (Last Inhabited Village on Tibetan Border)|Traditional Wooden Architecture",
            "image_url": "assets/images/itineraries/chitkul-village.jpg",
            "activity_type": "Trans-Himalayan Border Village Drive",
            "timing": "06:30 AM – 05:30 PM Mountain Drive",
            "meals": "Breakfast & Kinnauri Homestyle Dinner",
            "stay": "Rustic Riverside Cottage in Chitkul",
            "description": "Drive deep into Kinnaur along the rushing turquoise Baspa River. Arrive in Chitkul, the last inhabited village near the Indo-Tibetan border, featuring wooden houses, apple orchards, and sheer granite peaks."
        },
        {
            "day_number": 3,
            "title": "Chitkul to Kalpa — Kinner Kailash Golden Panorama",
            "spots": "Sutlej River Valley|Kalpa Village Apple Orchards|Immense Snow-Crowned Kinner Kailash (6,050m)|Golden Hour Time-Lapse",
            "image_url": "assets/images/itineraries/kinner-kailash.jpg",
            "activity_type": "Sacred Mountain Panorama & Golden Hour",
            "timing": "09:00 AM – 02:00 PM Short Drive",
            "meals": "Breakfast & Warm Apple Orchard Dinner",
            "stay": "Mountain-View Retreat in Kalpa",
            "description": "A shorter, scenic drive to Kalpa, sitting directly opposite the sacred Kinner Kailash peak (6,050m). Capture the sunset casting golden reflections on the snow-crowned cliffs."
        },
        {
            "day_number": 4,
            "title": "Kalpa to Kaza — The Desert Transition",
            "spots": "Khab Confluence (Sutlej & Spiti Rivers)|Nako Sacred Lake & Helipad|Cold Desert Checkpoint|Kaza Valley Hub",
            "image_url": "assets/images/itineraries/atal-tunnel-sissu.jpg",
            "activity_type": "Cold Desert Transition & Gorges",
            "timing": "06:30 AM – 05:00 PM High Altitude Crossing",
            "meals": "Breakfast, Roadside Tibetan Thukpa & Dinner",
            "stay": "Cozy Spitian Guesthouse in Kaza",
            "description": "Cross the high-altitude checkpoint where lush Kinnaur gives way to the lunar canyons and cold desert terrain of Spiti. Stop at high-altitude Nako Lake before reaching Kaza."
        },
        {
            "day_number": 5,
            "title": "Iconic Key Monastery & Kibber High Village",
            "spots": "1,000-Year-Old Key Monastery Fortress|Ancient Murals & Prayer Wheels|Kibber (One of World's Highest Villages)|Chicham Suspension Bridge",
            "image_url": "assets/images/itineraries/key-monastery.jpg",
            "activity_type": "Cliffside Tibetan Monastery & High Villages",
            "timing": "09:00 AM – 04:30 PM",
            "meals": "Breakfast & Traditional Spitian Herbal Dinner",
            "stay": "Cozy Spitian Guesthouse in Kaza",
            "description": "Tour the fortress-like Key Monastery stacked on a volcanic cone hill. Drive up to Kibber (4,270m) and cross the breathtaking Chicham Bridge suspended 150m above a deep gorge."
        },
        {
            "day_number": 6,
            "title": "Hikkim Highest Post Office, Langza Buddha & Komic",
            "spots": "Hikkim (World's Highest Post Office 4,400m)|Langza Giant Golden Buddha Statue|Marine Fossils Trail|Komic (Highest Motorrable Village 4,587m)",
            "image_url": "assets/images/itineraries/kullu-valley.jpg",
            "activity_type": "Highest Overland Circuit & Fossil Hunting",
            "timing": "09:00 AM – 05:00 PM",
            "meals": "Breakfast & Tibetan Momos Dinner",
            "stay": "Cozy Spitian Guesthouse in Kaza",
            "description": "Drive the ultimate high-altitude loop: send hand-stamped postcards from the world's highest post office in Hikkim (4,400m), photograph the giant golden Buddha facing snow peaks in Langza, and visit ancient Komic monastery."
        },
        {
            "day_number": 7,
            "title": "Kaza to Chandratal (Moon Lake) via Kunzum Pass (4,590m)",
            "spots": "Towering Kunzum Pass (4,590m) & Kunzum Mata Mandir|Off-Road Glacial Track|Pristine Turquoise Chandratal Lake|Starlit Camping",
            "image_url": "assets/images/itineraries/chandratal-lake.jpg",
            "activity_type": "High Pass Crossing & Glacial Lake Camping",
            "timing": "07:30 AM – 03:30 PM",
            "meals": "Breakfast & Warm Alpine Camp Stew",
            "stay": "Luxury Swiss Tents near Chandratal Lake",
            "description": "Cross the formidable Kunzum Pass at 4,590m, paying respects at the Buddhist stupas. Off-road deep into wilderness to camp beside the crystal-clear turquoise crescent of Chandratal Lake reflecting glaciers under the Milky Way."
        },
        {
            "day_number": 8,
            "title": "Chandratal to Manali via Chandra River & Atal Tunnel",
            "spots": "Rugged Chandra Riverbed Basha Track|Famous Chacha Chachi Dhaba at Batal|Atal Tunnel Engineering Crossing|Manali Cedar Woods",
            "image_url": "assets/images/itineraries/hadimba-temple.jpg",
            "activity_type": "Raw 4x4 Overland Riverbed Crossing",
            "timing": "06:30 AM – 04:00 PM",
            "meals": "Breakfast, Batal Dal Rice & Riverside Dinner",
            "stay": "Riverside Resort in Old Manali",
            "description": "Navigate the rugged unpaved riverbed tracks of Batal and Gramphu along the Chandra River. Cross back through the Atal Tunnel into the green cedar woods of Manali."
        },
        {
            "day_number": 9,
            "title": "Manali Rest, Recovery & Riverside Cafes",
            "spots": "Old Manali Cobblestone Cafe Lanes|Apple Orchard Walks|Artisan Bakeries & Massage Recovery",
            "image_url": "assets/images/itineraries/sarafa-bazaar.jpg",
            "activity_type": "Leisure, Wellness & Mountain Recovery",
            "timing": "Full Day at Leisure",
            "meals": "Breakfast & Multi-Cuisine Farewell Dinner",
            "stay": "Riverside Resort in Old Manali",
            "description": "Enjoy a slow-paced day of recovery in Old Manali's riverside cafes and bakeries, resting after the high-altitude expedition."
        },
        {
            "day_number": 10,
            "title": "Manali to Chandigarh / Delhi Departure",
            "spots": "Kullu Valley Mountain Descent|Beas River Highway|Chandigarh / Delhi Airport / Railway Station",
            "image_url": "assets/images/itineraries/beas-rafting.jpg",
            "activity_type": "Scenic Mountain Descent & Departure",
            "timing": "07:00 AM Departure",
            "meals": "Breakfast & Travel Refreshment",
            "stay": "Departure Day",
            "description": "Descend through the Kullu valley along the Beas River to Chandigarh or Delhi to conclude this bucket-list trans-Himalayan expedition."
        }
    ]
}

def populate():
    with app.app_context():
        total_updated = 0
        for dest_id, days in ENRICHED_ITINERARIES.items():
            for d in days:
                itin = TourItinerary.query.filter_by(destination_id=dest_id, day_number=d["day_number"]).first()
                if not itin:
                    itin = TourItinerary(destination_id=dest_id, day_number=d["day_number"])
                    db.session.add(itin)
                
                itin.title = d["title"]
                itin.description = d["description"]
                itin.spots = d.get("spots")
                itin.image_url = d.get("image_url")
                itin.activity_type = d.get("activity_type", "Exploration")
                itin.timing = d.get("timing")
                itin.meals = d.get("meals")
                itin.stay = d.get("stay")
                total_updated += 1
            
            print(f"Updated {len(days)} rich spot itineraries for Destination ID {dest_id}!")

        # Also enrich any other destination that doesn't have spots yet
        other_itins = TourItinerary.query.filter((TourItinerary.spots == None) | (TourItinerary.spots == '')).all()
        for it in other_itins:
            it.spots = f"Guided Exploration|Local Cultural Highlights|Scenic Photo Points"
            it.meals = None
            it.stay = None
            it.timing = "09:00 AM – 06:00 PM"
            if not it.image_url:
                it.image_url = "assets/images/destinations/taj-mahal.jpg"
            total_updated += 1

        db.session.commit()
        print(f"Successfully committed all {total_updated} rich itinerary items with spots, timing, meals, and images!")

if __name__ == "__main__":
    populate()
