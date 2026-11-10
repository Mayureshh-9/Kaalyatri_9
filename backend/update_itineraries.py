"""
Update Tour Packages & Itineraries from Downloaded Files.
KaalYatri Tours - Itinerary Integration Utility
"""
import os
import shutil
from datetime import datetime
from app import create_app
from models import db, Destination, TourItinerary, TravelDocument

DOWNLOADS_DIR = r"C:\Users\Mayuresh\Downloads"
DOCUMENTS_DEST_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "assets", "documents"))
os.makedirs(DOCUMENTS_DEST_DIR, exist_ok=True)

app = create_app()

def copy_pdf(src_filename, dest_filename):
    src_path = os.path.join(DOWNLOADS_DIR, src_filename)
    dest_path = os.path.join(DOCUMENTS_DEST_DIR, dest_filename)
    if os.path.exists(src_path):
        shutil.copy2(src_path, dest_path)
        size_kb = max(1, os.path.getsize(dest_path) // 1024)
        print(f"Copied {src_filename} -> {dest_filename} ({size_kb} KB)")
        return dest_filename, size_kb
    else:
        print(f"Warning: {src_path} not found!")
        return None, 0

def update_itineraries_for_destination(dest_id, days_list):
    TourItinerary.query.filter_by(destination_id=dest_id).delete()
    for d in days_list:
        itin = TourItinerary(
            destination_id=dest_id,
            day_number=d["day_number"],
            title=d["title"],
            description=d["description"],
            activity_type=d.get("activity_type", "Exploration")
        )
        db.session.add(itin)
    print(f"Set {len(days_list)} itinerary days for Destination ID {dest_id}")

def add_or_update_doc(title, doc_type, desc, filename, size_kb, destination_id):
    if not filename:
        return
    existing = TravelDocument.query.filter_by(file_name=filename).first()
    file_url = f"assets/documents/{filename}"
    if existing:
        existing.title = title
        existing.document_type = doc_type
        existing.description = desc
        existing.file_url = file_url
        existing.file_size_kb = size_kb
        existing.destination_id = destination_id
        existing.is_active = True
    else:
        doc = TravelDocument(
            title=title,
            document_type=doc_type,
            description=desc,
            file_url=file_url,
            file_name=filename,
            file_size_kb=size_kb,
            destination_id=destination_id,
            is_active=True
        )
        db.session.add(doc)
    print(f"Registered Travel Document: {title} ({filename}) for Dest ID {destination_id}")

def main():
    with app.app_context():
        # 1. HAMPI (Destination ID: 7) - Matched from hampi-boulders-beats-kaalyatri-itinerary.json & Hampi_Young_Group_Adventure_Tour 2.pdf
        hampi = Destination.query.get(7)
        if hampi:
            hampi.duration_days = 3
            hampi.year_label = "3D / 2N Action Tour"
            hampi.short_description = "Action-packed Hampi trip designed for young groups: boulder treks, epic sunsets, lake chills, and cafe vibes."
            hampi.description = (
                "Built for high energy, epic photo spots, and laid-back evenings. Explore the ancient ruins of the Vijayanagara Empire, "
                "scramble up granite boulder hills for golden sunset panoramas, glide on round coracle boats at Sanapur Lake, and "
                "experience bohemian riverside cafe culture under starlit skies."
            )
            hampi.highlights = "Virupaksha & Vittala Stone Chariot|Matanga & Hemakuta Hill Sunset Treks|Sanapur Lake Coracle Ride|Anjanadri Hill Dawn Climb & Anegundi Mopeds"

        hampi_days = [
            {
                "day_number": 1,
                "title": "Rugged Treks & Epic Sunsets",
                "description": "Morning cross over to the main ruins. Kick off at ancient Virupaksha Temple and wander through old Hampi Bazaar for vintage finds and street snacks. Afternoon hike up boulder trails of Hemakuta Hill to view monolithic Ganeshas and balancing rocks. Late afternoon rocky scramble up Matanga Hill for the absolute best 360-degree sunset panorama.",
                "activity_type": "Trek & Sunset Walk"
            },
            {
                "day_number": 2,
                "title": "Icon Ruins & Lake Chill",
                "description": "Early morning visit to iconic Vijaya Vittala Temple, famous Stone Chariot, and musical pillars before crowds arrive. Midday architectural speed-run: Lotus Mahal, Elephant Stables, and Royal Enclosure stepwell. Afternoon drift on circular coracle boats at pristine Sanapur Lake. Night cafe hopping in Sanapur with live jam sessions and bohemian vibes.",
                "activity_type": "Heritage & Coracle Sail"
            },
            {
                "day_number": 3,
                "title": "Sunrise Peaks & Two-Wheeled Exploration",
                "description": "Dawn 5:00 AM climb of 570+ stone steps up Anjanadri Hill (Monkey Temple) for sunrise over paddy fields and granite boulders. Rent mopeds to cruise scenic village roads of Anegundi surrounded by coconut trees. Late lunch at a hidden garden cafe before onward departure.",
                "activity_type": "Sunrise Trek & Departure"
            }
        ]
        update_itineraries_for_destination(7, hampi_days)
        hampi_file, hampi_size = copy_pdf("Hampi_Young_Group_Adventure_Tour 2.pdf", "Hampi_Young_Group_Adventure_Tour.pdf")
        add_or_update_doc(
            "Hampi Boulders & Beats Official Itinerary",
            "Itinerary PDF",
            "Complete 3-day action itinerary for young groups with stay guides, coracle boat spots, and boulder routes.",
            hampi_file, hampi_size, 7
        )

        # 2. DWARKA & SOMNATH (Destination ID: 12) - Matched from Saurashtra_Sacred_Circuit_Itinerary.pdf
        dwarka = Destination.query.get(12)
        if dwarka:
            dwarka.duration_days = 5
            dwarka.year_label = "5D / 4N Sacred Circuit"
            dwarka.short_description = "Hour-by-hour pilgrimage to Western Dham shrines: Dwarkadhish, Bet Dwarka, Somnath Jyotirlinga & Girnar ropeway."
            dwarka.highlights = "Dwarkadhish Jagat Mandir Evening Aarti|Sudama Setu & Gomti Ghat Walk|Bet Dwarka Island Ferry & Nageshwar Jyotirlinga|Somnath Oceanfront Aarti & Sound-Light Show|Girnar Ropeway to Ambaji Temple Peak"

        dwarka_days = [
            {
                "day_number": 1,
                "title": "Departure from Mumbai along Western Coastline",
                "description": "Board the Saurashtra Mail (22945) or Mumbai Central - Okha SF Express (22969) from Mumbai. Rest well and enjoy the overnight journey across the scenic Western coastal railway track.",
                "activity_type": "Overnight Train Transit"
            },
            {
                "day_number": 2,
                "title": "Dwarka Sacred Circuit & Gomti Ghat",
                "description": "Morning arrival at Dwarka Station and hotel check-in. Walk across the scenic Sudama Setu suspension bridge over Gomti River and explore historic Gomti Ghat steps. Proceed to grand Dwarkadhish Temple early to attend magnificent evening Aarti and sacred Dhvajaji flag-changing ritual.",
                "activity_type": "Temple Darshan & Aarti"
            },
            {
                "day_number": 3,
                "title": "Bet Dwarka & Transit to Somnath Jyotirlinga",
                "description": "Morning visit to Rukmini Devi Temple, drive to Nageshwar Jyotirlinga, and ferry from Okha Jetty to explore Bet Dwarka. Afternoon scenic 5-hour drive via Porbandar to Somnath. Evening Somnath Jyotirlinga oceanfront sunset darshan, followed by the legendary Sound & Light Show narrated by Amitabh Bachchan.",
                "activity_type": "Jyotirlinga & Coastal Darshan"
            },
            {
                "day_number": 4,
                "title": "Coastal Shrines & Girnar Ropeway Ascend (Somnath to Junagadh)",
                "description": "Morning visit to peaceful Triveni Sangam holy confluence and historic Bhalka Tirth. Short 2-hour transfer to Junagadh and check-in near Girnar Taleti. Ride Asia's longest temple ropeway at Girnar Ropeway climbing to Ambaji Temple peak for breathtaking panoramic valley views.",
                "activity_type": "Shrines & Girnar Ropeway"
            },
            {
                "day_number": 5,
                "title": "Junagadh Heritage Footprints & Return Journey",
                "description": "Explore Junagadh's historical marvels: the stunning Indo-Islamic-Gothic Mahabat Maqbara and ancient rock fortifications of Uparkot Fort. Board scheduled return train (Veraval-Bandra SF Express / via Rajkot) bound for Mumbai.",
                "activity_type": "Heritage Walk & Departure"
            }
        ]
        update_itineraries_for_destination(12, dwarka_days)
        dwarka_file, dwarka_size = copy_pdf("Saurashtra_Sacred_Circuit_Itinerary.pdf", "Saurashtra_Sacred_Circuit_Itinerary.pdf")
        add_or_update_doc(
            "Saurashtra Sacred Circuit (Dwarka, Somnath & Girnar) Itinerary",
            "Itinerary PDF",
            "An optimized 5-day hour-by-hour pilgrimage & heritage blueprint with reality checklists.",
            dwarka_file, dwarka_size, 12
        )

        # 3. MANALI & ROHTANG / HIMACHAL (Destination ID: 10) - Matched from Himachal_Curated_Itineraries.pdf
        manali = Destination.query.get(10)
        if manali:
            manali.duration_days = 6
            manali.year_label = "6D / 5N Peaks & Valleys"
            manali.highlights = "Colonial Ridge & Mall Road in Shimla|Viceregal Lodge & Kufri Mountain Vistas|Pandoh Dam & Beas River Scenic Drive|16th-Century Hadimba Cedar Forest Temple|Engineering Marvel of Atal Tunnel to Sissu|Kullu White-Water River Rafting"

        manali_days = [
            {
                "day_number": 1,
                "title": "Arrival in Shimla via Himalayan Foothills",
                "description": "Drive up from Chandigarh or Delhi into the lower Himalayas. Spend evening capturing timeless golden-hour light along historic Mall Road and The Ridge, framing grand neo-Gothic colonial silhouettes against the twilight sky.",
                "activity_type": "Heritage Ridge Walk"
            },
            {
                "day_number": 2,
                "title": "Shimla Architectural Heritage & Kufri Mountain Vistas",
                "description": "Wander through sprawling grounds of historic Viceregal Lodge (Indian Institute of Advanced Study). In afternoon, transition to Kufri for wide-angle snow-capped mountain vistas, cedar valley frames, and nature trails.",
                "activity_type": "Colonial Architecture & Nature"
            },
            {
                "day_number": 3,
                "title": "Scenic River Ascent to Manali via Kullu Valley",
                "description": "Embark on picturesque 7-8 hour transit along rushing Beas River. Halts at Pandoh Dam and winding roads of Kullu Valley offering breathtaking mountain vistas and local wool weaver looms.",
                "activity_type": "Scenic River Drive"
            },
            {
                "day_number": 4,
                "title": "Hadimba Ancient Cedar Woods & Old Manali Bohemian Cafes",
                "description": "Step directly into dense, majestic cedar canopy of 16th-century multi-tiered wooden Hadimba Devi Temple. Afternoon spent exploring vibrant storefronts, artisan studios, and riverside cafe culture of Old Manali.",
                "activity_type": "Cedar Woods & Cafe Culture"
            },
            {
                "day_number": 5,
                "title": "Atal Tunnel Marvel & Raw Sissu Valley (Lahaul)",
                "description": "Pass through world-renowned engineering marvel of Atal Tunnel to witness dramatic landscape transition. Emerge into raw high-contrast valley of Sissu in Lahaul, surrounded by towering mountain walls and immense waterfalls.",
                "activity_type": "Alpine Tunnel & Waterfalls"
            },
            {
                "day_number": 6,
                "title": "Kullu White-Water Rafting & Departure",
                "description": "Descend through Kullu Valley with dynamic stop for white-water river rafting on Beas River, before onward transit to Chandigarh/Delhi airport or railway station.",
                "activity_type": "River Rafting & Departure"
            }
        ]
        update_itineraries_for_destination(10, manali_days)
        himachal_file, himachal_size = copy_pdf("Himachal_Curated_Itineraries.pdf", "Himachal_Curated_Itineraries.pdf")
        add_or_update_doc(
            "Himachal Curated Express Itineraries",
            "Itinerary PDF",
            "Curated route showcasing contrast-heavy high peaks, colonial heritage, Atal tunnel, and Parvati valley.",
            himachal_file, himachal_size, 10
        )

        # 4. UDAIPUR (Destination ID: 9) - Extracted from Rajasthan_10_Day_Full_Itinerary.pdf
        udaipur = Destination.query.get(9)
        if udaipur:
            udaipur.duration_days = 4
            udaipur.year_label = "4D / 3N Mewar Royalty"
            udaipur.highlights = "Sunset Cruise on Lake Pichola|City Palace Mirrored Galleries Tour|Jagdish Temple & Saheliyon Ki Bari|Monsoon Palace Sajjangarh Sunset Panorama|Dharohar Folk Dance at Bagore Ki Haveli"

        udaipur_days = [
            {
                "day_number": 1,
                "title": "Arrival & Sunset Boat Ride on Lake Pichola",
                "description": "Arrive in Udaipur and settle into a cozy lakeside heritage property. Board an iconic sunset boat ride on the shimmering waters of Lake Pichola, gliding past floating Lake Palace and island pavilions of Jag Mandir.",
                "activity_type": "Lake Cruise & Welcome"
            },
            {
                "day_number": 2,
                "title": "Royal City Palace, Jagdish Temple & Saheliyon Ki Bari",
                "description": "Explore the massive City Palace complex of mirrored galleries and courtyards overlooking water. Step outside to view detailed stone carvings of active 17th-century Jagdish Temple, then stroll through marble pavilions and lotus fountains of Saheliyon Ki Bari.",
                "activity_type": "Palace & Gardens Tour"
            },
            {
                "day_number": 3,
                "title": "Ranakpur Jain Marble Marvel & Monsoon Palace Sunset",
                "description": "Morning scenic excursion into Aravalli hills to marvel at 1,444 uniquely carved pillars of Ranakpur Jain Temple. Late afternoon drive up winding hill road to Monsoon Palace (Sajjangarh) for panoramic sunset over lakes and wildlife sanctuary.",
                "activity_type": "Heritage Temple & Sunset"
            },
            {
                "day_number": 4,
                "title": "Dharohar Folk Dance & Old Bazaar Departure",
                "description": "Enjoy breakfast by the lake. Shop for Mewari miniature paintings, silver jewelry, and Bandhani textiles in old market squares before transfer to Udaipur Airport/station.",
                "activity_type": "Cultural Bazaars & Departure"
            }
        ]
        update_itineraries_for_destination(9, udaipur_days)

        # 5. CHAR DHAM YATRA 2026 (New Flagship Destination ID: 16) - Matched from KaalYatri_CharDham_2026_Updated_Itinerary.pdf
        chardham = Destination.query.filter(Destination.name.ilike("%Char Dham Yatra%")).first()
        if not chardham:
            chardham = Destination(
                name="Char Dham Yatra 2026 — Sacred Uttarakhand Circuit",
                era="Vedic Devbhoomi",
                year_label="9D / 8N Flagship Pilgrimage",
                short_description="Official Kaal Yatri 9-day Char Dham Yatra covering Yamunotri, Gangotri, Kedarnath & Badrinath with guided support.",
                description=(
                    "Embark on the ultimate sacred pilgrimage across the Garhwal Himalayas. Our complete 9 Days / 8 Nights Char Dham circuit "
                    "includes pickup from Haridwar/Rishikesh, AC transport, curated stays, delicious Satvik meals, biometric registration support, "
                    "and dedicated Gujarati/Hindi/English speaking Himalayan tour coordinators."
                ),
                price_inr=24999.00,
                duration_days=9,
                difficulty="Adventurous",
                image_emoji="🕉️",
                image_url="assets/images/destinations/kedarnath.jpg",
                location="Uttarakhand",
                category="dham",
                rating=5.0,
                accent_color="#e07b39",
                highlights="Yamunotri & Gangotri Holy Shrines|Kedarnath Himalayan Peak Darshan|Badrinath & Mana Border Village|Haridwar & Rishikesh Ganga Aarti",
                is_featured=True
            )
            db.session.add(chardham)
            db.session.flush()
        else:
            chardham.duration_days = 9
            chardham.year_label = "9D / 8N Flagship Pilgrimage"
            chardham.price_inr = 24999.00

        chardham_days = [
            {
                "day_number": 1,
                "title": "Haridwar / Rishikesh to Barkot (180 KM | 7–8 Hrs)",
                "description": "Early morning pickup (6:00 AM) from Haridwar/Rishikesh. Scenic mountain drive along foothills passing Mussoorie bypass and Kempty Falls to Barkot. Rest and prepare for Yamunotri trek.",
                "activity_type": "Scenic Mountain Drive"
            },
            {
                "day_number": 2,
                "title": "Barkot to Sacred Yamunotri Dham & Return (45 KM Drive + 6 KM Trek)",
                "description": "Drive to Janki Chatti. Embark on 6 KM scenic trek along Yamuna river to Yamunotri Temple. Holy dip in Surya Kund thermal spring, offer prayers at Divya Shila, and Badri darshan. Evening return to Barkot.",
                "activity_type": "Trek & Holy Darshan"
            },
            {
                "day_number": 3,
                "title": "Barkot to Uttarkashi along Bhagirathi River (100 KM | 4–5 Hrs)",
                "description": "Scenic drive to historic temple town of Uttarkashi along Bhagirathi river. Check into hotel and visit ancient Kashi Vishwanath Temple with its sacred 26-foot copper trident (Trishul) and Shakti Temple.",
                "activity_type": "Heritage Temple Visit"
            },
            {
                "day_number": 4,
                "title": "Uttarkashi to Gangotri Dham & Return (100 KM One Side | 4–5 Hrs)",
                "description": "Drive through picturesque Harsil Valley and apple orchards to Gangotri Dham at 3,100m. Holy dip in Bhagirathi River, attend puja ceremonies at Gangotri Temple, and view Submerged Shivling. Return to Uttarkashi.",
                "activity_type": "River Dip & Darshan"
            },
            {
                "day_number": 5,
                "title": "Uttarkashi to Guptkashi / Sitapur (220 KM | 8–9 Hrs)",
                "description": "Long trans-Himalayan mountain drive past Tehri Dam lake and ascending into sacred Mandakini river valley via Tilwara and Agastyamuni to Guptkashi/Sitapur base camp. Biometric token assistance for Kedarnath.",
                "activity_type": "Scenic Valley Transit"
            },
            {
                "day_number": 6,
                "title": "Guptkashi / Sonprayag to Holy Kedarnath Temple (30 KM Drive + 16 KM Trek)",
                "description": "Drive to Sonprayag/Gaurikund. Embark on 16-18 KM sacred trek or helicopter shuttle to Kedarnath at 3,584m altitude. Check into camp/lodge and attend divine evening Maha Aarti outside the stone temple amidst glacier walls.",
                "activity_type": "Sacred Peak Trek & Aarti"
            },
            {
                "day_number": 7,
                "title": "Kedarnath Morning Darshan & Transit to Badrinath (230 KM | 10–11 Hrs)",
                "description": "Attend early morning Shubhkamna Darshan. Descend to Gaurikund and commence mountain transfer via Chopta alpine meadows and Joshimath to sacred Badrinath Dham. Check into hotel.",
                "activity_type": "Morning Darshan & Transit"
            },
            {
                "day_number": 8,
                "title": "Badrinath Darshan, Mana Village & Rudraprayag (160 KM | 6–7 Hrs)",
                "description": "Morning holy bath in natural sulfur Tapt Kund followed by Badri Vishal darshan. Visit Mana — 'First Indian Village' on Indo-Tibetan border, Bhim Pul natural rock bridge, and Vyas Gufa. Afternoon drive to Rudraprayag.",
                "activity_type": "Holy Bath & Mana Tour"
            },
            {
                "day_number": 9,
                "title": "Rudraprayag to Rishikesh & Haridwar Departure (160–180 KM | 6–7 Hrs)",
                "description": "Drive down along Alaknanda and Bhagirathi. Stop at Devprayag to witness sacred holy sangam where holy Ganga is born. Conclude journey in Rishikesh/Haridwar with attendance at Triveni Ghat Aarti before departure.",
                "activity_type": "Sangam Halt & Departure"
            }
        ]
        update_itineraries_for_destination(chardham.id, chardham_days)
        chardham_file, chardham_size = copy_pdf("KaalYatri_CharDham_2026_Updated_Itinerary.pdf", "KaalYatri_CharDham_2026_Updated_Itinerary.pdf")
        add_or_update_doc(
            "KaalYatri Char Dham Yatra 2026 Official Itinerary",
            "Itinerary PDF",
            "Detailed 9 Days / 8 Nights itinerary covering Yamunotri, Gangotri, Kedarnath, and Badrinath with package inclusions and emergency contacts.",
            chardham_file, chardham_size, chardham.id
        )

        # 6. GRAND RAJASTHAN 10-DAY ROYAL CIRCUIT (New Flagship Destination ID: 17) - Matched from Rajasthan_10_Day_Full_Itinerary.pdf
        rajasthan_full = Destination.query.filter(Destination.name.ilike("%Grand Rajasthan%")).first()
        if not rajasthan_full:
            rajasthan_full = Destination(
                name="The Grand Rajasthan Royal Circuit — Citadels, Deserts & Lakes",
                era="Rajputana Royalty",
                year_label="10D / 9N Royal Expedition",
                short_description="Complete 10-day state circuit connecting Jaipur, Bikaner, Pushkar, Jodhpur and Udaipur with iconic forts and desert stays.",
                description=(
                    "The ultimate comprehensive 10-day Rajasthan journey balancing scenic driving stretches with deep heritage exploration. "
                    "Wander through Jaipur's pink bazaars and Amber fort, marvel at Bikaner's gold-leaf Junagarh palace, walk along Pushkar's 52 holy ghats, "
                    "scale Jodhpur's blue city citadel Mehrangarh, and sail Lake Pichola at sunset in royal Udaipur."
                ),
                price_inr=29999.00,
                duration_days=10,
                difficulty="Moderate",
                image_emoji="🏰",
                image_url="assets/images/destinations/jaipur.jpg",
                location="Rajasthan",
                category="heritage",
                rating=4.9,
                accent_color="#f5c542",
                highlights="Amber Fort & Nahargarh Sunset in Jaipur|Junagarh Fort & Bikaner Sandstone Havelis|Holy Pushkar Lake 52 Bathing Ghats|Mehrangarh Fort & Jodhpur Blue City|Lake Pichola Sunset Cruise & Udaipur City Palace",
                is_featured=True
            )
            db.session.add(rajasthan_full)
            db.session.flush()

        rajasthan_days = [
            {
                "day_number": 1,
                "title": "Jaipur Arrival & Old City Bazaars",
                "description": "Arrive in Jaipur and settle into a cozy heritage homestay in city center. Spend late afternoon viewing intricate facade of Hawa Mahal. In evening, explore Johari Bazaar for block-printed textiles and local jewelry, followed by traditional dinner.",
                "activity_type": "Heritage Walk & Bazaars"
            },
            {
                "day_number": 2,
                "title": "Jaipur Fortresses & Astronomical Wonders",
                "description": "Start early at Amber Fort, exploring its massive courtyards and glittering Sheesh Mahal. In afternoon, visit City Palace galleries and giant astronomical instruments at Jantar Mantar. Catch sunset over city basin from Nahargarh Fort ramparts.",
                "activity_type": "Fort Excursion & Sunset"
            },
            {
                "day_number": 3,
                "title": "Bikaner: Desert Gateway, Junagarh & Havelis",
                "description": "Morning drive northwest to Bikaner (~5.5 hours). Check into desert resort. Visit magnificent Junagarh Fort with preserved gold-leaf interiors. Rickshaw ride through old city red sandstone havelis and fresh Bikaneri Bhujia food walk.",
                "activity_type": "Desert Fortress & Havelis"
            },
            {
                "day_number": 4,
                "title": "Deshnoke Karni Mata Temple & Pushkar Holy Lake",
                "description": "Morning detour to famous Karni Mata Temple in Deshnoke. Drive south to spiritual oasis of Pushkar (~4.5 hours). Evening walk along 52 sacred bathing ghats surrounding Pushkar Lake, listening to temple chants and evening aarti bells.",
                "activity_type": "Sacred Sites & Ghats"
            },
            {
                "day_number": 5,
                "title": "Pushkar Brahma Temple & Jodhpur Royal Palaces",
                "description": "Visit Pushkar's rare Lord Brahma Temple. Afternoon drive west into Marwar to reach Jodhpur (~4 hours). Tour grand Umaid Bhawan Palace museum and royal vintage car collection.",
                "activity_type": "Brahma Temple & Royal Palace"
            },
            {
                "day_number": 6,
                "title": "Jodhpur: Geometric Stepwells & Indigo Blue City",
                "description": "Morning at sharp geometric architecture of Toorji Ka Jhalra Bavdi 18th-century stepwell. Navigate bustling spice lanes of Clock Tower Sadar Market. Evening photography walk through Navchokiya neighborhood's iconic indigo-blue houses.",
                "activity_type": "Stepwells & Blue City Walk"
            },
            {
                "day_number": 7,
                "title": "Mehrangarh Mighty Fortress & Jaswant Thada",
                "description": "Ascend Mehrangarh Fort Way for close-up views of sheer cliff walls. Detailed guided tour of sprawling palace museums, courtyards, and battlements. Afternoon walk down to Jaswant Thada carved white marble cenotaph beside the lake.",
                "activity_type": "Fortress Tour & Cenotaphs"
            },
            {
                "day_number": 8,
                "title": "Jodhpur to Udaipur via Ranakpur & Lake Pichola Cruise",
                "description": "Scenic drive south to Udaipur (~5 hours) stopping mid-way at spectacular 1,444-pillar Ranakpur Jain Temple in Aravalli hills. Check into lakeside hotel. Board iconic sunset boat ride on Lake Pichola past Lake Palace and Jag Mandir.",
                "activity_type": "Temple Architecture & Sunset Cruise"
            },
            {
                "day_number": 9,
                "title": "Udaipur: City Palace, Jagdish Temple & Monsoon Palace",
                "description": "Morning exploring massive City Palace complex of mirrored galleries overlooking water. Visit 17th-century carved Jagdish Temple and lotus fountains of Saheliyon Ki Bari. Sunset drive up winding hill to Monsoon Palace (Sajjangarh) for panoramic lake vistas.",
                "activity_type": "Palaces & Panoramic Sunsets"
            },
            {
                "day_number": 10,
                "title": "Lakeside Farewell & Onward Departure",
                "description": "Relaxed breakfast by the lake and final souvenir shopping for Mewari paintings or silver jewelry before heading to Udaipur Airport or railway station for onward departure.",
                "activity_type": "Departure"
            }
        ]
        update_itineraries_for_destination(rajasthan_full.id, rajasthan_days)
        rajasthan_file, rajasthan_size = copy_pdf("Rajasthan_10_Day_Full_Itinerary.pdf", "Rajasthan_10_Day_Full_Itinerary.pdf")
        add_or_update_doc(
            "The 10-Day Rajasthan Circuit Complete Itinerary",
            "Itinerary PDF",
            "Balanced 10-day route integrating Jaipur, Bikaner, Pushkar, Jodhpur, and Udaipur with pro tips and accommodation guide.",
            rajasthan_file, rajasthan_size, rajasthan_full.id
        )

        # 7. MADHYA PRADESH SPIRITUAL & HERITAGE TOUR (New Destination ID: 18) - Matched from MP_Spiritual_Heritage_Tour_Itinerary.pdf
        mp = Destination.query.filter(Destination.name.ilike("%Madhya Pradesh%")).first()
        if not mp:
            mp = Destination(
                name="Madhya Pradesh — Spiritual Jyotirlingas & Royal Heritage",
                era="Ancient Malwa & Holkar",
                year_label="5D / 4N Sacred Circuit",
                short_description="Sacred pilgrimage to Mahakaleshwar & Omkareshwar Jyotirlingas, royal Maheshwar fort, Mandu monuments & Indore food walk.",
                description=(
                    "Experience the spiritual and historical jewel of Central India. Attend the divine Bhasma Aarti at Mahakaleshwar, "
                    "marvel at the grand Mahakal Lok corridor, take a holy dip during Narmada Aarti at Omkareshwar, walk Queen Ahilyabai's "
                    "palace fort in Maheshwar, uncover Mandu's Afghan architecture, and savor Indore's legendary Sarafa night food market."
                ),
                price_inr=11999.00,
                duration_days=5,
                difficulty="Easy",
                image_emoji="🛕",
                image_url="assets/images/destinations/varanasi.jpg",
                location="Madhya Pradesh",
                category="dham",
                rating=4.9,
                accent_color="#d4904f",
                highlights="Mahakaleshwar Jyotirlinga & Grand Mahakal Lok|Early Morning Bhasma Aarti & Kal Bhairav|Omkareshwar Jyotirlinga & Narmada Aarti|Royal Maheshwar Fort & Ahilya Ghat|Mandu Heritage Monuments & Sarafa Night Food Walk",
                is_featured=True
            )
            db.session.add(mp)
            db.session.flush()

        mp_days = [
            {
                "day_number": 1,
                "title": "Arrival in Ujjain & Holy Mahakaleshwar Darshan",
                "description": "Arrival at Ujjain. Proceed for sacred Mahakaleshwar Jyotirlinga Darshan, explore the breathtaking grand Mahakal Lok corridor, and attend peaceful evening Ram Ghat Aarti on Kshipra river.",
                "activity_type": "Jyotirlinga & Corridor Walk"
            },
            {
                "day_number": 2,
                "title": "Bhasma Aarti & Sacred Temples of Ujjain",
                "description": "Attend early morning divine Bhasma Aarti at Mahakal. Visit revered Kal Bhairav Temple, ancient Mangalnath Temple (astrological center), and historic Sandipani Ashram where Lord Krishna studied.",
                "activity_type": "Holy Rituals & Temples"
            },
            {
                "day_number": 3,
                "title": "Journey to Omkareshwar Jyotirlinga & Narmada Aarti",
                "description": "Travel to island shrine of Omkareshwar on holy Narmada River. Perform Omkareshwar Jyotirlinga Darshan, visit ancient Mamleshwar Temple, and participate in serene evening Narmada Aarti. Overnight near Maheshwar.",
                "activity_type": "Island Jyotirlinga Darshan"
            },
            {
                "day_number": 4,
                "title": "Royal Maheshwar Fort & Mandu Heritage Monuments",
                "description": "Explore majestic Maheshwar Fort and walk down Queen Ahilyabai's stone Ahilya Ghat. Drive to legendary Mandu for comprehensive heritage tour of Jahaz Mahal and Hindola Mahal. Evening transfer to Indore.",
                "activity_type": "Fortresses & Heritage"
            },
            {
                "day_number": 5,
                "title": "Indore Cultural Exploration & Sarafa Night Food Walk",
                "description": "Visit famous Khajrana Ganesh Temple and historic 7-story Holkar Rajwada Palace. Spend evening indulging in culinary delicacies at legendary Sarafa Bazaar night street food market before departure.",
                "activity_type": "Culture & Culinary Walk"
            }
        ]
        update_itineraries_for_destination(mp.id, mp_days)
        mp_file, mp_size = copy_pdf("MP_Spiritual_Heritage_Tour_Itinerary.pdf", "MP_Spiritual_Heritage_Tour_Itinerary.pdf")
        add_or_update_doc(
            "Madhya Pradesh Spiritual & Heritage Tour Itinerary",
            "Itinerary PDF",
            "Complete 4 Nights / 5 Days route blueprint from Mumbai to Ujjain, Omkareshwar, Maheshwar, Mandu, and Indore.",
            mp_file, mp_size, mp.id
        )

        # 8. SPITI VALLEY OFFBEAT ADVENTURE (New Flagship Destination ID: 19) - Matched from Spiti_Valley_Offbeat_Itinerary.pdf
        spiti = Destination.query.filter(Destination.name.ilike("%Spiti%")).first()
        if not spiti:
            spiti = Destination(
                name="Spiti Valley — High Monasteries & Cold Desert Overland",
                era="Trans-Himalayan Tibetan",
                year_label="10D / 9N Overland Circuit",
                short_description="Rugged high-altitude 10-day road trip exploring Chitkul, Kalpa, Key Monastery, Hikkim, Chandratal Lake & Kunzum Pass.",
                description=(
                    "A rugged, high-altitude road trip designed for epic wilderness storytelling and extreme geometric landscapes. "
                    "Explore deep cold-desert terrain, millennia-old cliffside Tibetan monasteries, the world's highest post office at Hikkim, "
                    "and camp beside pristine turquoise glacial waters at Chandratal Lake before crossing through the Atal Tunnel."
                ),
                price_inr=26999.00,
                duration_days=10,
                difficulty="Adventurous",
                image_emoji="🏔️",
                image_url="assets/images/destinations/ladakh.jpg",
                location="Himachal Pradesh",
                category="adventure",
                rating=5.0,
                accent_color="#3b82f6",
                highlights="Chitkul - Last Indian Village on Tibetan Border|Golden Hour over Kinner Kailash Peaks at Kalpa|1000-Year-Old Key Monastery & Kibber High Village|World’s Highest Post Office in Hikkim & Langza Buddha|Turquoise Chandratal Lake Camping & Kunzum Pass 4590m",
                is_featured=True
            )
            db.session.add(spiti)
            db.session.flush()

        spiti_days = [
            {
                "day_number": 1,
                "title": "Ascent to Shimla Foothills",
                "description": "Drive from Chandigarh or Delhi up into lower Himalayas. Acclimatize to altitude while catching crisp dusk views over mountain foothills.",
                "activity_type": "Mountain Transit & Acclimatization"
            },
            {
                "day_number": 2,
                "title": "Shimla to Chitkul — The Last Indian Village (Kinnaur)",
                "description": "Drive deep into Kinnaur along rushing Baspa River. Arrive in Chitkul, the last inhabited village near Indo-Tibetan border, featuring traditional wooden houses and massive granite peaks.",
                "activity_type": "Border Village Excursion"
            },
            {
                "day_number": 3,
                "title": "Chitkul to Kalpa — Kinner Kailash Golden Panorama",
                "description": "Incredibly scenic drive to Kalpa, sitting directly opposite immense snow-crowned Kinner Kailash peaks, casting golden reflections at sunset.",
                "activity_type": "High Peak Panoramic Walk"
            },
            {
                "day_number": 4,
                "title": "Kalpa to Kaza — The Desert Transition",
                "description": "Cross high-altitude checkpoint as lush Kinnaur gives way to stark, lunar-like canyons and cold desert gorges of Spiti Valley. Arrive at Kaza hub.",
                "activity_type": "Trans-Himalayan Transit"
            },
            {
                "day_number": 5,
                "title": "Iconic Key Monastery & Kibber High Village",
                "description": "Tour 1,000-year-old fortress-like Key Monastery stacked on volcanic cone hill. Drive up to Kibber, one of world's highest permanently inhabited villages overlooking deep canyons.",
                "activity_type": "Monastery Tour & Photography"
            },
            {
                "day_number": 6,
                "title": "Hikkim Highest Post Office, Langza Buddha & Komic",
                "description": "Explore highest overland circuit: send a postcard from world's highest post office in Hikkim (4,400m), photograph giant Langza Buddha statue, and visit ancient Komic monastery.",
                "activity_type": "High Altitude Overlands"
            },
            {
                "day_number": 7,
                "title": "Kaza to Chandratal (Moon Lake) via Kunzum Pass (4,590m)",
                "description": "Cross towering Kunzum Pass at 4,590m. Off-road deep into wilderness to camp near pristine turquoise Chandratal Lake reflecting glaciers under star-studded skies.",
                "activity_type": "Glacial Lake Camping"
            },
            {
                "day_number": 8,
                "title": "Chandratal to Manali via Chandra River & Atal Tunnel",
                "description": "Navigate raw off-road dirt tracks along Chandra riverbed, passing iconic Chacha Chachi dhaba. Cross back into lush cedar woods of Manali via engineering marvel Atal Tunnel.",
                "activity_type": "Off-Road Mountain Crossing"
            },
            {
                "day_number": 9,
                "title": "Manali Rest, Recovery & Riverside Cafes",
                "description": "Slow recovery day enjoying artisan bakeries and riverside cafes in Old Manali after high-altitude expedition.",
                "activity_type": "Leisure & Wellness"
            },
            {
                "day_number": 10,
                "title": "Manali to Chandigarh / Delhi Departure",
                "description": "Scenic descent along Beas river down to Chandigarh or Delhi to conclude the bucket-list Himalayan overland loop.",
                "activity_type": "Departure"
            }
        ]
        update_itineraries_for_destination(spiti.id, spiti_days)
        spiti_file, spiti_size = copy_pdf("Spiti_Valley_Offbeat_Itinerary.pdf", "Spiti_Valley_Offbeat_Itinerary.pdf")
        add_or_update_doc(
            "The Ultimate Offbeat Spiti Adventure Itinerary",
            "Itinerary PDF",
            "Comprehensive 10-Day Spiti Valley Circuit guide with high-altitude acclimatization and gear essentials.",
            spiti_file, spiti_size, spiti.id
        )

        # 9. Also populate remaining packages so 100% of destinations have day-by-day itineraries!
        # Goa (8)
        goa_days = [
            {"day_number": 1, "title": "Arrival & Sunset Beach Walk", "description": "Welcome check-in at beachfront resort. Sunset stroll on Candolim beach followed by Goan seafood dinner.", "activity_type": "Beach Walk"},
            {"day_number": 2, "title": "Fontainhas Latin Quarter & Catamaran Sail", "description": "Guided walking tour through historic pastel-hued Portuguese villas of Fontainhas. Evening private catamaran cruise on Mandovi River with music.", "activity_type": "Heritage & Sail"},
            {"day_number": 3, "title": "Dudhsagar Waterfalls & Spice Plantation", "description": "Jeep safari to roaring Dudhsagar waterfalls in Mollem National Park. Authentic Goan buffet lunch at tropical spice plantation.", "activity_type": "Jeep Safari & Nature"},
            {"day_number": 4, "title": "Anjuna Flea Market & Departure", "description": "Morning souvenir shopping at vibrant beachfront flea markets and coastal brunch before airport transfer.", "activity_type": "Departure"}
        ]
        update_itineraries_for_destination(8, goa_days)

        # Kashmir (11)
        kashmir_days = [
            {"day_number": 1, "title": "Srinagar Arrival & Dal Lake Luxury Houseboat", "description": "Traditional welcome at Dal Lake. Private sunset Shikara ride with Kahwa tea past floating lotus gardens.", "activity_type": "Shikara Ride"},
            {"day_number": 2, "title": "Mughal Gardens & Shankaracharya Temple", "description": "Visit terraced royal Mughal gardens of Shalimar Bagh and Nishat Bagh. Panoramic views of Srinagar valley from hilltop Shankaracharya temple.", "activity_type": "Gardens & Heritage"},
            {"day_number": 3, "title": "Gulmarg Meadow of Flowers & Gondola Ride", "description": "Drive to Gulmarg. Take Phase 1 & Phase 2 Gondola cable car up to 13,780 ft snowline at Kongdoori and Apharwat Peak.", "activity_type": "Gondola Snow Excursion"},
            {"day_number": 4, "title": "Pahalgam Valley of Shepherds", "description": "Scenic transit through saffron fields of Pampore and pine forests to Pahalgam. Evening riverside walk along Lidder River.", "activity_type": "Valley Transit"},
            {"day_number": 5, "title": "Betaab Valley & Aru Valley Pony Trek", "description": "Excursion to pristine Betaab Valley (named after the Bollywood hit) and Aru Valley with lush alpine meadows.", "activity_type": "Meadows & Pony Trek"},
            {"day_number": 6, "title": "Old Srinagar Silk & Pashmina Walk & Departure", "description": "Morning visit to old city artisans for authentic handwoven Pashmina shawls and walnut wood craft, followed by airport transfer.", "activity_type": "Crafts & Departure"}
        ]
        update_itineraries_for_destination(11, kashmir_days)

        # Puri (13)
        puri_days = [
            {"day_number": 1, "title": "Puri Arrival & Jagannath Temple Darshan", "description": "Arrival in Puri. Guided darshan at 12th-century Shree Jagannath Temple, experiencing the sacred rituals and tasting genuine Anand Bazaar Mahaprasad.", "activity_type": "Holy Darshan & Prasad"},
            {"day_number": 2, "title": "UNESCO Konark Sun Temple & Chandrabhaga Beach", "description": "Morning drive along Marine Drive to Konark Sun Temple, marveling at the 24 gigantic carved stone chariot wheels. Afternoon relaxation at Chandrabhaga Beach.", "activity_type": "Architectural Wonder"},
            {"day_number": 3, "title": "Chilika Lake Dolphin Cruise & Departure", "description": "Scenic boat cruise on Asia's largest brackish lagoon at Chilika (Satapada) to spot Irrawaddy dolphins and migratory birds before departure.", "activity_type": "Lagoon Cruise & Departure"}
        ]
        update_itineraries_for_destination(13, puri_days)

        # Leh Ladakh (14)
        ladakh_days = [
            {"day_number": 1, "title": "Leh Arrival & High Altitude Acclimatization", "description": "Flight into Leh at 11,500 ft. Mandatory complete rest for acclimatization. Evening leisurely walk around Leh Market and Shanti Stupa at sunset.", "activity_type": "Acclimatization"},
            {"day_number": 2, "title": "Ancient Monasteries & Hall of Fame", "description": "Visit Thiksey Monastery (resembling Lhasa's Potala Palace), Shey Palace, Sindhu Ghat, and the Kargil War Memorial Hall of Fame.", "activity_type": "Monastery & Heritage"},
            {"day_number": 3, "title": "Khardung La Pass Crossing to Nubra Valley", "description": "Drive over Khardung La Pass (17,982 ft), one of the world's highest motorable passes. Descend into Nubra Valley and ride double-humped Bactrian camels on Hunder sand dunes.", "activity_type": "High Pass & Camel Safari"},
            {"day_number": 4, "title": "Diskit Giant Maitreya & Transit to Pangong Tso", "description": "Visit Diskit Monastery with its 106-foot statue of Maitreya Buddha. Scenic overland drive along Shyok River to world-famous color-shifting Pangong Tso Lake (14,270 ft).", "activity_type": "Overland Transit & Lake Views"},
            {"day_number": 5, "title": "Pangong Golden Sunrise & Return via Chang La", "description": "Witness surreal sunrise over Pangong Lake as colors shift from deep blue to turquoise. Cross high-altitude Chang La Pass (17,590 ft) returning to Leh.", "activity_type": "Sunrise & Return Drive"},
            {"day_number": 6, "title": "Ladakh Departure", "description": "Morning transfer to Kushok Bakula Rimpochee Airport for onward flight with unforgettable memories of the Himalayas.", "activity_type": "Departure"}
        ]
        update_itineraries_for_destination(14, ladakh_days)

        # Amritsar (15)
        amritsar_days = [
            {"day_number": 1, "title": "Golden Temple Sacred Darshan & Night Illumination", "description": "Arrival in Amritsar. Evening visit to Sri Harmandir Sahib (Golden Temple) glowing in the holy Amrit Sarovar lake, followed by participation in the serene Palki Sahib night ceremony.", "activity_type": "Sacred Darshan & Night Palki"},
            {"day_number": 2, "title": "Jallianwala Bagh, Langar Seva & Wagah Border Ceremony", "description": "Morning visit to historic Jallianwala Bagh and volunteer seva in the world's largest community kitchen (Guru Ka Langar). Afternoon drive to Wagah Border for the high-octane sunset retreat ceremony.", "activity_type": "Community Seva & Wagah Retreat"},
            {"day_number": 3, "title": "Partition Museum, Amritsari Kulcha Trail & Departure", "description": "Explore poignant Partition Museum in Town Hall. Taste legendary butter-soaked Amritsari Kulchas and creamy Lassi in heritage streets before airport/railway departure.", "activity_type": "Culinary & Departure"}
        ]
        update_itineraries_for_destination(15, amritsar_days)

        db.session.commit()
        print("\nAll database updates committed successfully!")

if __name__ == "__main__":
    main()
