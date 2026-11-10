import re
import io
from typing import Dict, Any, List, Optional
from pypdf import PdfReader


def extract_text_from_pdf(file_bytes: bytes) -> Dict[str, Any]:
    """
    Extracts text page-by-page from an uploaded PDF stream using pypdf.
    Returns page count, full raw text, and page list.
    """
    stream = io.BytesIO(file_bytes)
    reader = PdfReader(stream)
    page_count = len(reader.pages)
    pages_text = []

    for i, page in enumerate(reader.pages):
        page_str = page.extract_text() or ""
        pages_text.append({
            "pageNumber": i + 1,
            "text": page_str.strip()
        })

    full_text = "\n\n".join([p["text"] for p in pages_text if p["text"]])
    return {
        "pageCount": page_count,
        "rawText": full_text,
        "pages": pages_text
    }


def clean_line(text: str) -> str:
    """Strip excess whitespace and special characters."""
    return re.sub(r"[ \t]+", " ", text).strip()


def extract_duration(text: str) -> Dict[str, int]:
    """
    Finds duration like '5 Days / 4 Nights', '6D/5N', '3 Nights 4 Days' etc.
    """
    # Pattern: 5 Days / 4 Nights or 5 Days & 4 Nights
    m1 = re.search(r"(\d+)\s*(?:days?|d)\s*(?:[/&,\-–—\s]+(\d+)\s*(?:nights?|n))?", text, re.IGNORECASE)
    if m1:
        days = int(m1.group(1))
        nights = int(m1.group(2)) if m1.group(2) else max(days - 1, 1)
        return {"days": days, "nights": nights}

    # Pattern: 4 Nights / 5 Days
    m2 = re.search(r"(\d+)\s*(?:nights?|n)\s*(?:[/&,\-–—\s]+(\d+)\s*(?:days?|d))", text, re.IGNORECASE)
    if m2:
        nights = int(m2.group(1))
        days = int(m2.group(2))
        return {"days": days, "nights": nights}

    return {"days": 0, "nights": 0}


def extract_route(text: str) -> Optional[str]:
    """
    Looks for route definitions like 'Delhi -> Agra -> Jaipur' or 'Route: Varanasi - Prayagraj - Ayodhya'
    """
    m = re.search(r"(?:Route|Circuit|Covering|Destinations?)\s*[:–—\-]\s*([^\n\r]{5,100})", text, re.IGNORECASE)
    if m:
        return clean_line(m.group(1))

    # Look for chained arrows or dashes between capital city names
    arrow_pattern = re.search(r"([A-Z][a-zA-Z\s]{2,15}\s*(?:->|→|-|–)\s*[A-Z][a-zA-Z\s]{2,15}(?:\s*(?:->|→|-|–)\s*[A-Z][a-zA-Z\s]{2,15})+)", text)
    if arrow_pattern:
        return clean_line(arrow_pattern.group(1))

    return None


def extract_inclusions_exclusions(text: str) -> Dict[str, List[str]]:
    """
    Extracts inclusions and exclusions lists using section headers.
    """
    inclusions: List[str] = []
    exclusions: List[str] = []

    # Find Inclusions block
    inc_pattern = re.search(
        r"(?:^|\n)\s*(?:INCLUSIONS?|PACKAGE INCLUDES?|WHAT(?:'S| IS) INCLUDED|TOUR INCLUSIONS?)\s*[:–—\-\n]"
        r"(.*?)"
        r"(?=(?:\n\s*(?:EXCLUSIONS?|PACKAGE EXCLUDES?|WHAT(?:'S| IS) NOT INCLUDED|TOUR EXCLUSIONS?|IMPORTANT\s+NOTES?|TERMS\b|PAYMENT\b|CANCELLATION\b))|\Z)",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if inc_pattern:
        raw_inc = inc_pattern.group(1).strip()
        lines = re.split(r"[\n\r]+", raw_inc)
        for line in lines:
            cleaned = re.sub(r"^[\s•\-\*\✓\✔\+]+|^\s*\d+[\.\)\-]\s*", "", line).strip()
            if cleaned and len(cleaned) > 2 and not re.match(r"^(inclusions?|includes?)\b", cleaned, re.IGNORECASE):
                inclusions.append(cleaned)

    # Find Exclusions block
    exc_pattern = re.search(
        r"(?:^|\n)\s*(?:EXCLUSIONS?|PACKAGE EXCLUDES?|WHAT(?:'S| IS) NOT INCLUDED|TOUR EXCLUSIONS?)\s*[:–—\-\n]"
        r"(.*?)"
        r"(?=(?:\n\s*(?:INCLUSIONS?|PACKAGE INCLUDES?|IMPORTANT\s+NOTES?|TERMS\b|PAYMENT\b|CANCELLATION\b))|\Z)",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if exc_pattern:
        raw_exc = exc_pattern.group(1).strip()
        lines = re.split(r"[\n\r]+", raw_exc)
        for line in lines:
            cleaned = re.sub(r"^[\s•\-\*\✗\✖\+]+|^\s*\d+[\.\)\-]\s*", "", line).strip()
            if cleaned and len(cleaned) > 2 and not re.match(r"^(exclusions?|excludes?)\b", cleaned, re.IGNORECASE):
                exclusions.append(cleaned)

    return {
        "inclusions": inclusions,
        "exclusions": exclusions
    }


def extract_notes_and_guidelines(text: str) -> List[str]:
    """
    Extracts important notes, travel advisories, and terms.
    """
    notes: List[str] = []
    notes_pattern = re.search(
        r"(?:IMPORTANT NOTES?|TRAVEL ADVISORY|GUIDELINES?|TERMS & CONDITIONS?|GENERAL NOTES?)\s*[:–—\-\n]"
        r"(.*?)"
        r"(?=(?:\n\s*(?:INCLUSIONS?|EXCLUSIONS?|PAYMENT\s+POLICY|HOTEL\s+DETAILS?|THANK YOU)\b)|\Z)",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if notes_pattern:
        raw_notes = notes_pattern.group(1).strip()
        lines = re.split(r"[\n\r]+", raw_notes)
        for line in lines:
            cleaned = re.sub(r"^[\s•\-\*\d\.\)\!]+", "", line).strip()
            if cleaned and len(cleaned) > 4:
                notes.append(cleaned)
    return notes


def parse_itinerary_days(text: str) -> List[Dict[str, Any]]:
    """
    Detects Day 1, Day 2, Day 03 etc. and extracts each day's title, body,
    meals, overnight stay, and activity points.
    """
    # Regex to capture Day headers
    # Matches:
    # Day 1: Varanasi Arrival & Ganga Aarti
    # Day 02 - Sarnath Excursion
    # DAY 3 : Departure
    day_regex = re.compile(
        r"(?:^|\n)\s*(?:#+\s*)?(?:DAY|Day)\s*[-–—:]?\s*0*([0-9]{1,2})\s*[:–—\-–\|\.]?\s*([^\n\r]*)",
        re.IGNORECASE
    )

    matches = list(day_regex.finditer(text))
    if not matches:
        return []

    days_data = []

    for idx, match in enumerate(matches):
        day_num = int(match.group(1))
        day_title = clean_line(match.group(2) or "")
        start_pos = match.end()

        # End of this day is the start of next day, or start of inclusions/exclusions/notes
        if idx + 1 < len(matches):
            end_pos = matches[idx + 1].start()
        else:
            # Check if there is an Inclusions/Exclusions/Notes header after this day
            tail_cut = re.search(
                r"(?:\n\s*(?:INCLUSIONS?|EXCLUSIONS?|PACKAGE INCLUDES?|IMPORTANT NOTES?|TERMS|HOTEL DETAILS?)\b)",
                text[start_pos:],
                re.IGNORECASE
            )
            if tail_cut:
                end_pos = start_pos + tail_cut.start()
            else:
                end_pos = len(text)

        day_body = text[start_pos:end_pos].strip()

        # If day_title was empty, look for the first non-empty line of the body
        if not day_title:
            body_lines = [l.strip() for l in day_body.splitlines() if l.strip()]
            if body_lines:
                day_title = body_lines[0]
                day_body = "\n".join(body_lines[1:]).strip()

        # Clean title
        day_title = re.sub(r"^[:–—\-–\|\.]+", "", day_title).strip()
        if not day_title:
            day_title = f"Expedition & Sightseeing - Day {day_num}"

        # Extract meals
        meals = None
        meals_match = re.search(r"(?:Meals?|Meal Plan|Food)\s*[:–—\-]\s*([^\n\r]+)", day_body, re.IGNORECASE)
        if meals_match:
            meals = clean_line(meals_match.group(1))
        else:
            # Detect keywords
            found_meals = []
            if re.search(r"\bbreakfast\b", day_body, re.IGNORECASE):
                found_meals.append("Breakfast")
            if re.search(r"\blunch\b", day_body, re.IGNORECASE):
                found_meals.append("Lunch")
            if re.search(r"\bdinner\b", day_body, re.IGNORECASE):
                found_meals.append("Dinner")
            if found_meals:
                meals = " & ".join(found_meals)

        # Extract stay/overnight
        stay = None
        stay_match = re.search(r"(?:Overnight|Stay|Night Stay|Hotel)\s*(?:at|in|:)?\s*([^\n\r]+)", day_body, re.IGNORECASE)
        if stay_match:
            stay_cand = clean_line(stay_match.group(1))
            # avoid matching huge paragraphs
            if len(stay_cand) < 80:
                stay = stay_cand

        # Extract activity bullet points or sentences
        activities = []
        for line in day_body.splitlines():
            sline = line.strip()
            if re.match(r"^[\s•\-\*\d\.\)\✓\✔]+", sline) and len(sline) > 5:
                act = re.sub(r"^[\s•\-\*\d\.\)\✓\✔]+", "", sline).strip()
                if len(act) > 3 and not re.match(r"^(meals?|stay|hotel|overnight)\b", act, re.IGNORECASE):
                    activities.append(act)

        # Clean description by removing isolated metadata headers if needed
        clean_desc = re.sub(r"(?:Meals?|Stay|Overnight)\s*[:–—\-][^\n\r]+", "", day_body, flags=re.IGNORECASE).strip()
        clean_desc = re.sub(r"\n{3,}", "\n\n", clean_desc)

        days_data.append({
            "day_number": day_num,
            "title": day_title,
            "description": clean_desc or day_body,
            "meals": meals or "Breakfast included",
            "stay": stay or "Premium Heritage Hotel / Resort",
            "activities": activities[:6]
        })

    return days_data


def detect_tour_title(text: str, filename: str = "") -> str:
    """
    Attempts to identify the tour name from the beginning of text or filename.
    """
    lines = [clean_line(l) for l in text.splitlines() if clean_line(l)]
    if not lines:
        return "KaalYatri Curated Sacred & Heritage Itinerary"

    # Check for explicit label
    for line in lines[:10]:
        m = re.search(r"(?:Tour Name|Package Name|Itinerary Name|Tour Title|Trip)\s*[:–—\-]\s*(.+)", line, re.IGNORECASE)
        if m and len(m.group(1).strip()) > 4:
            return m.group(1).strip()

    # Look through first 5 lines for a prominent title
    for line in lines[:5]:
        lower = line.lower()
        if any(kw in lower for kw in ["yatra", "tour", "expedition", "circuit", "journey", "darshan", "heritage", "triangle", "pilgrimage", "safari"]):
            # remove leading/trailing noise
            candidate = re.sub(r"^(welcome to|itinerary for|detailed itinerary of)\s*", "", line, flags=re.IGNORECASE).strip()
            if 6 <= len(candidate) <= 80:
                return candidate

    # Fallback to first line if reasonably short and capitalized
    first = lines[0]
    if 6 <= len(first) <= 70 and not first.lower().startswith("day 1"):
        return first

    # Fallback to filename
    if filename:
        clean_fn = re.sub(r"\.pdf$", "", filename, flags=re.IGNORECASE)
        clean_fn = re.sub(r"[-_]+", " ", clean_fn).title()
        if len(clean_fn) > 3:
            return f"{clean_fn} - KaalYatri Special"

    return "KaalYatri Curated Heritage & Sacred Itinerary"


def parse_itinerary_complete(raw_text: str, filename: str = "itinerary.pdf", page_count: int = 1) -> Dict[str, Any]:
    """
    Master parser that turns raw PDF or copied text into a full KaalYatri Theme
    template data structure.
    """
    title = detect_tour_title(raw_text, filename)
    duration = extract_duration(raw_text)
    route = extract_route(raw_text)
    inc_exc = extract_inclusions_exclusions(raw_text)
    notes = extract_notes_and_guidelines(raw_text)
    days = parse_itinerary_days(raw_text)

    # If duration wasn't explicitly found in text, infer from days count
    if duration["days"] == 0 and days:
        duration["days"] = len(days)
        duration["nights"] = max(len(days) - 1, 1)
    elif duration["days"] == 0:
        duration["days"] = 5
        duration["nights"] = 4

    # If no days parsed, synthesize at least 1 day from the text
    if not days and raw_text.strip():
        days = [
            {
                "day_number": 1,
                "title": "Arrival & Sacred Heritage Tour",
                "description": raw_text[:600].strip(),
                "meals": "Breakfast & Traditional Dinner",
                "stay": "KaalYatri Partner Heritage Hotel",
                "activities": ["Warm traditional welcome", "Heritage monument exploration", "Evening cultural immersion"]
            }
        ]

    # Default inclusions if empty
    default_inclusions = [
        f"{duration['nights']} Nights luxury heritage hotel / boutique stay",
        "Daily gourmet breakfast and selected royal dinners",
        "Chauffeur-driven private AC vehicle for all transfers & sightseeing",
        "Kaalyatri tour escort and local guide",
        "VIP priority temple darshan & sacred rituals pass (where applicable)",
        "All state taxes, toll taxes, parking fees, and driver allowances"
    ]

    # Default exclusions if empty
    default_exclusions = [
        "International / Domestic Airfare or Train tickets",
        "Personal expenses, laundry, telephone calls, and room mini-bar",
        "Camera, drone, and videography permit fees at heritage sites",
        "Optional adventure rides, boat safaris, or helicopter transfers",
        "Any item or service not explicitly listed under Inclusions"
    ]

    # Default notes
    default_notes = [
        "Carry valid Government-issued Photo Identification (Aadhaar / Passport / Voter ID).",
        "Modest traditional attire is recommended for visits to sacred temples and sanctums.",
        "Itinerary schedule may be dynamically adjusted for optimal weather or darshan timings.",
        "Kaalyatri trip coordinator support throughout your tour."
    ]

    inclusions = inc_exc["inclusions"] if inc_exc["inclusions"] else default_inclusions
    exclusions = inc_exc["exclusions"] if inc_exc["exclusions"] else default_exclusions
    final_notes = notes if notes else default_notes

    # Derive highlights
    highlights = []
    if route:
        highlights.append(f"Route: {route}")
    for d in days[:4]:
        if d.get("title") and len(d["title"]) < 50:
            highlights.append(d["title"])

    if len(highlights) < 3:
        highlights.extend([
            "VIP expedited entry to timeless monuments",
            "Soul-stirring twilight aarti & cultural storytelling",
            "Handpicked luxury heritage accommodation"
        ])

    return {
        "status": 1,
        "fileName": filename,
        "pageCount": page_count,
        "title": title,
        "subtitle": f"An Extraordinary {duration['days']} Days / {duration['nights']} Nights Journey through Sacred Eras",
        "durationDays": duration["days"],
        "durationNights": duration["nights"],
        "route": route or "Sacred Indian Circuit",
        "era": "Timeless Vedic & Royal Heritage",
        "hotelCategory": "4-Star & 5-Star Heritage Palaces",
        "vehicleType": "Chauffeur-Driven Luxury AC Innova / Coach",
        "priceEstimate": duration["days"] * 4500,
        "days": days,
        "inclusions": inclusions,
        "exclusions": exclusions,
        "highlights": highlights[:6],
        "notes": final_notes,
        "rawText": raw_text
    }
