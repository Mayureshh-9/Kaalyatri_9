"""
Seed & Migrate all Tour Itinerary Spots into the dedicated itinerary_spots table.
KaalYatri Tours - Normalized Spots Architecture
"""
from app import create_app
from models import db, TourItinerary, ItinerarySpot

app = create_app()

SPOT_DETAILS = {
    # Madhya Pradesh
    "Mahakaleshwar Jyotirlinga": {
        "tag": "Sacred Jyotirlinga",
        "best_time": "06:00 AM – 11:00 AM / 06:00 PM – 08:30 PM",
        "image_url": "assets/images/itineraries/mahakal-lok.jpg",
        "description": "One of the 12 sacred Jyotirlingas, where Lord Shiva resides as the Lord of Time and Death (Mahakal)."
    },
    "Grand Mahakal Lok Corridor": {
        "tag": "Architectural Corridor Walk",
        "best_time": "05:00 PM – 09:00 PM (Illuminated)",
        "image_url": "assets/images/itineraries/mahakal-lok.jpg",
        "description": "A 900-meter grand corridor adorned with 108 intricately carved stone Shiva pillars, murals, and fountain ponds."
    },
    "Ram Ghat Sacred Kshipra Aarti": {
        "tag": "Evening River Aarti",
        "best_time": "06:30 PM – 07:30 PM",
        "image_url": "assets/images/itineraries/bhasma-aarti.jpg",
        "description": "Ancient ghat on the banks of holy Kshipra river where evening brass lamps and Vedic chants echo across water."
    },
    "Harshiddhi Shaktipeeth": {
        "tag": "Historic Shakti Shrine",
        "best_time": "07:00 PM (Deepastambha Illumination)",
        "image_url": "assets/images/itineraries/bhasma-aarti.jpg",
        "description": "One of the 51 Shaktipeeths, celebrated for its towering 1,000-lamp deepastambhas lit at dusk."
    },
    "Early Morning Bhasma Aarti": {
        "tag": "Sacred Ash Ritual",
        "best_time": "04:00 AM – 06:00 AM",
        "image_url": "assets/images/itineraries/bhasma-aarti.jpg",
        "description": "World-renowned pre-dawn ritual where sacred holy ash is offered to Lord Mahakal."
    },
    "Kal Bhairav Temple": {
        "tag": "Tantric Shiva Shrine",
        "best_time": "08:00 AM – 12:00 PM",
        "image_url": "assets/images/itineraries/bhasma-aarti.jpg",
        "description": "Ancient temple of the guardian deity of Ujjain, featuring centuries-old unique liquor offerings."
    },
    "Mangalnath Navagraha Temple": {
        "tag": "Astrological Sanctuary",
        "best_time": "10:00 AM – 01:00 PM",
        "image_url": "assets/images/itineraries/omkareshwar.jpg",
        "description": "Considered the astrological center of Earth and the birth place of Mars (Mangal Graha) in Vedic astronomy."
    },
    "Historic Sandipani Ashram": {
        "tag": "Vedic Gurukul Heritage",
        "best_time": "02:00 PM – 05:00 PM",
        "image_url": "assets/images/itineraries/omkareshwar.jpg",
        "description": "The sacred hermitage where Lord Krishna, Balarama, and Sudama studied 64 arts in 64 days."
    },
    "Omkareshwar Island Mandir": {
        "tag": "Island Jyotirlinga",
        "best_time": "08:00 AM – 12:30 PM",
        "image_url": "assets/images/itineraries/omkareshwar.jpg",
        "description": "Situated on Mandhata island naturally shaped like the 'Om' syllable in the Narmada River."
    },
    "Mamleshwar Amareshwar Shrine": {
        "tag": "Historic 10th-Century Temple",
        "best_time": "11:00 AM – 02:00 PM",
        "image_url": "assets/images/itineraries/omkareshwar.jpg",
        "description": "Located across the river, recognized as the counterpart temple completing the Omkareshwar Jyotirlinga darshan."
    },
    "Narmada River Holy Dip & Ghats": {
        "tag": "Sacred River Bath & Sail",
        "best_time": "Sunset / Twilight",
        "image_url": "assets/images/itineraries/omkareshwar.jpg",
        "description": "Holy river dip and boat crossing across the serene waters of Narmada."
    },
    "Queen Ahilyabai Maheshwar Fort": {
        "tag": "Royal Palace Fortress",
        "best_time": "09:00 AM – 12:00 PM",
        "image_url": "assets/images/itineraries/maheshwar-fort.jpg",
        "description": "18th-century citadel of Queen Ahilyabai Holkar towering above the Narmada with exquisite stone jaali work."
    },
    "Ahilya Ghat on Narmada": {
        "tag": "Heritage Riverbank Steps",
        "best_time": "08:00 AM – 11:00 AM",
        "image_url": "assets/images/itineraries/maheshwar-fort.jpg",
        "description": "One of India's most picturesque river ghats, paved with massive stone carvings and temples."
    },
    "Mandu Jahaz Mahal (Ship Palace)": {
        "tag": "Afghan Palace Marvel",
        "best_time": "02:00 PM – 04:30 PM",
        "image_url": "assets/images/itineraries/maheshwar-fort.jpg",
        "description": "Floating palace built between two artificial lakes, creating the optical illusion of a vessel at anchor."
    },
    "Hindola Mahal (Swinging Palace)": {
        "tag": "Tilted Wall Architecture",
        "best_time": "03:30 PM – 05:00 PM",
        "image_url": "assets/images/itineraries/maheshwar-fort.jpg",
        "description": "Ancient audience hall famed for its sloping 77-degree walls and expansive arched halls."
    },
    "Roopmati Pavilion": {
        "tag": "High Scenic Viewpoint",
        "best_time": "05:00 PM – 06:30 PM (Golden Hour)",
        "image_url": "assets/images/itineraries/maheshwar-fort.jpg",
        "description": "Romantic hilltop pavilion overlooking the boundless Narmada river valley."
    },
    "Khajrana Ganesh Mandir": {
        "tag": "Wished-Fulfilling Shrine",
        "best_time": "09:00 AM – 11:30 AM",
        "image_url": "assets/images/itineraries/sarafa-bazaar.jpg",
        "description": "Historic Ganesha temple built in 1735 by Queen Ahilyabai Holkar to safeguard the deity from invaders."
    },
    "7-Story Holkar Rajwada Palace": {
        "tag": "Indo-Saracenic Palace",
        "best_time": "12:00 PM – 03:00 PM",
        "image_url": "assets/images/itineraries/sarafa-bazaar.jpg",
        "description": "Seven-story palace combining Maratha, Mughal, and French architectural elements in the heart of Indore."
    },
    "Kanch Mandir (Glass Temple)": {
        "tag": "Belgian Glass Temple",
        "best_time": "03:00 PM – 05:00 PM",
        "image_url": "assets/images/itineraries/sarafa-bazaar.jpg",
        "description": "Jain temple completely surfaced inside with intricate colored glass mosaics, mirrors, and chandeliers."
    },
    "Legendary Sarafa Night Street Food Bazaar": {
        "tag": "Culinary Night Safari",
        "best_time": "08:30 PM – 12:00 AM",
        "image_url": "assets/images/itineraries/sarafa-bazaar.jpg",
        "description": "Jewelry market by day that transforms by night into India's most vibrant vegetarian street-food haven."
    }
}

def seed_spots():
    with app.app_context():
        # Clear existing spots to prevent duplicates
        ItinerarySpot.query.delete()

        all_itins = TourItinerary.query.all()
        created_count = 0

        for itin in all_itins:
            raw_spots = [s.strip() for s in (itin.spots or "").split("|") if s.strip()]
            if not raw_spots:
                raw_spots = [f"{itin.title} Highlight", "Scenic Photography Point", "Local Heritage Exploration"]

            for idx, spot_name in enumerate(raw_spots):
                meta = SPOT_DETAILS.get(spot_name, {})
                image_url = meta.get("image_url") or itin.image_url or "assets/images/destinations/taj-mahal.jpg"
                tag = meta.get("tag") or itin.activity_type or "Exploration"
                best_time = meta.get("best_time") or itin.timing or "Morning / Evening"
                desc = meta.get("description") or f"Curated sightseeing visit and guided exploration of {spot_name}."

                spot = ItinerarySpot(
                    itinerary_id=itin.id,
                    name=spot_name,
                    description=desc,
                    image_url=image_url,
                    activity_tag=tag,
                    best_time=best_time,
                    display_order=idx
                )
                db.session.add(spot)
                created_count += 1

        db.session.commit()
        print(f"Successfully created and linked {created_count} individual ItinerarySpot records across all itineraries!")

if __name__ == "__main__":
    seed_spots()
