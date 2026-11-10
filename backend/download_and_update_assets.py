"""Download all project images to frontend/src/assets/images and update database to use local asset paths."""
import os
import shutil
import urllib.request
from app import create_app
from models import db, Destination, HeroBanner, GalleryImage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_ASSETS = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend", "src", "assets", "images"))

DEST_DIR = os.path.join(FRONTEND_ASSETS, "destinations")
HERO_DIR = os.path.join(FRONTEND_ASSETS, "hero")
GALLERY_DIR = os.path.join(FRONTEND_ASSETS, "gallery")

os.makedirs(DEST_DIR, exist_ok=True)
os.makedirs(HERO_DIR, exist_ok=True)
os.makedirs(GALLERY_DIR, exist_ok=True)

DESTINATION_DOWNLOADS = [
    ("kedarnath.jpg", "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=1200&q=80"),
    ("badrinath.jpg", "https://images.unsplash.com/photo-1609766857041-ed402ea8069a?auto=format&fit=crop&w=1200&q=80"),
    ("varanasi.jpg", "https://images.unsplash.com/photo-1561361513-2d000a50f0dc?auto=format&fit=crop&w=1200&q=80"),
    ("taj-mahal.jpg", "https://images.unsplash.com/photo-1564507592333-c60657eea523?auto=format&fit=crop&w=1200&q=80"),
    ("jaipur.jpg", "https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=1200&q=80"),
    ("kerala.jpg", "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=1200&q=80"),
    ("hampi.jpg", "https://images.unsplash.com/photo-1590736704728-f4730bb30770?auto=format&fit=crop&w=1200&q=80"),
    ("goa.jpg", "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=1200&q=80"),
    ("udaipur.jpg", "https://images.unsplash.com/photo-1615836245337-f5b9b2303f10?auto=format&fit=crop&w=1200&q=80"),
    ("manali.jpg", "https://images.unsplash.com/photo-1605649487212-47bdab064df7?auto=format&fit=crop&w=1200&q=80"),
    ("kashmir.jpg", "https://images.unsplash.com/photo-1598091383021-15ddea10925d?auto=format&fit=crop&w=1200&q=80"),
    ("dwarka.jpg", "https://images.unsplash.com/photo-1567157577867-05ccb1388e66?auto=format&fit=crop&w=1200&q=80"),
    ("puri.jpg", "https://images.unsplash.com/photo-1559592413-7cec4d0cae2b?auto=format&fit=crop&w=1200&q=80"),
    ("ladakh.jpg", "https://images.unsplash.com/photo-1581793745862-99fde7fa73d2?auto=format&fit=crop&w=1200&q=80"),
    ("amritsar.jpg", "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=1200&q=80"),
]

HERO_DOWNLOADS = [
    ("taj-mahal.jpg", "https://images.unsplash.com/photo-1564507592333-c60657eea523?auto=format&fit=crop&w=2000&q=85"),
    ("kedarnath.jpg", "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=2000&q=85"),
    ("kerala.jpg", "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=2000&q=85"),
    ("jaipur.jpg", "https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=2000&q=85"),
    ("badrinath.jpg", "https://images.unsplash.com/photo-1609766857041-ed402ea8069a?auto=format&fit=crop&w=2000&q=85"),
    ("varanasi.jpg", "https://images.unsplash.com/photo-1561361513-2d000a50f0dc?auto=format&fit=crop&w=2000&q=85"),
]

GALLERY_DOWNLOADS = [
    ("taj-mahal.jpg", "https://images.unsplash.com/photo-1564507592333-c60657eea523?auto=format&fit=crop&w=600&q=80"),
    ("kedarnath.jpg", "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=600&q=80"),
    ("alleppey.jpg", "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=600&q=80"),
    ("amber-fort.jpg", "https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=600&q=80"),
    ("dal-lake.jpg", "https://images.unsplash.com/photo-1598091383021-15ddea10925d?auto=format&fit=crop&w=600&q=80"),
    ("ganga-aarti.jpg", "https://images.unsplash.com/photo-1561361513-2d000a50f0dc?auto=format&fit=crop&w=600&q=80"),
    ("hampi.jpg", "https://images.unsplash.com/photo-1590736704728-f4730bb30770?auto=format&fit=crop&w=600&q=80"),
    ("golden-temple.jpg", "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=600&q=80"),
]

OTHER_DOWNLOADS = [
    (os.path.join(FRONTEND_ASSETS, "faq-travel.jpg"), "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=600&q=80"),
]

def download_file(url, target_path):
    if os.path.exists(target_path) and os.path.getsize(target_path) > 1000:
        print(f"Already exists: {os.path.basename(target_path)}")
        return True
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
        )
        with urllib.request.urlopen(req, timeout=15) as resp, open(target_path, "wb") as f:
            shutil.copyfileobj(resp, f)
        print(f"Downloaded: {os.path.basename(target_path)} ({os.path.getsize(target_path)} bytes)")
        return True
    except Exception as e:
        print(f"Error downloading {url} -> {target_path}: {e}")
        return False

def main():
    print("=== Downloading Destination Images ===")
    for fname, url in DESTINATION_DOWNLOADS:
        target = os.path.join(DEST_DIR, fname)
        download_file(url, target)

    print("\n=== Downloading Hero Banner Images ===")
    for fname, url in HERO_DOWNLOADS:
        target = os.path.join(HERO_DIR, fname)
        download_file(url, target)

    print("\n=== Downloading Gallery Images ===")
    for fname, url in GALLERY_DOWNLOADS:
        target = os.path.join(GALLERY_DIR, fname)
        download_file(url, target)

    print("\n=== Downloading Other Images ===")
    for target, url in OTHER_DOWNLOADS:
        download_file(url, target)

    # Create placeholder fallback
    taj_src = os.path.join(DEST_DIR, "taj-mahal.jpg")
    placeholder_dst = os.path.join(FRONTEND_ASSETS, "placeholder.jpg")
    if os.path.exists(taj_src):
        shutil.copyfile(taj_src, placeholder_dst)
        print("Created placeholder.jpg")

    print("\n=== Updating Database with Local Asset Paths ===")
    app = create_app()
    with app.app_context():
        # 1. Update Destinations
        dest_map = {
            1: "assets/images/destinations/kedarnath.jpg",
            2: "assets/images/destinations/badrinath.jpg",
            3: "assets/images/destinations/varanasi.jpg",
            4: "assets/images/destinations/taj-mahal.jpg",
            5: "assets/images/destinations/jaipur.jpg",
            6: "assets/images/destinations/kerala.jpg",
            7: "assets/images/destinations/hampi.jpg",
            8: "assets/images/destinations/goa.jpg",
            9: "assets/images/destinations/udaipur.jpg",
            10: "assets/images/destinations/manali.jpg",
            11: "assets/images/destinations/kashmir.jpg",
            12: "assets/images/destinations/dwarka.jpg",
            13: "assets/images/destinations/puri.jpg",
            14: "assets/images/destinations/ladakh.jpg",
            15: "assets/images/destinations/amritsar.jpg",
        }
        for d in Destination.query.all():
            if d.id in dest_map:
                d.image_url = dest_map[d.id]
                print(f"Updated Destination #{d.id} ({d.name}) -> {d.image_url}")

        # 2. Update Hero Banners
        banners = HeroBanner.query.order_by(HeroBanner.id).all()
        hero_paths = [
            "assets/images/hero/taj-mahal.jpg",
            "assets/images/hero/kedarnath.jpg",
            "assets/images/hero/kerala.jpg",
            "assets/images/hero/jaipur.jpg",
            "assets/images/hero/badrinath.jpg",
            "assets/images/hero/varanasi.jpg",
        ]
        for i, b in enumerate(banners):
            if i < len(hero_paths):
                b.image_url = hero_paths[i]
                print(f"Updated HeroBanner #{b.id} ({b.title}) -> {b.image_url}")

        # 3. Update Gallery Images
        gallery_map = {
            1: "assets/images/gallery/taj-mahal.jpg",
            2: "assets/images/gallery/kedarnath.jpg",
            3: "assets/images/gallery/alleppey.jpg",
            4: "assets/images/gallery/amber-fort.jpg",
            5: "assets/images/gallery/dal-lake.jpg",
            6: "assets/images/gallery/ganga-aarti.jpg",
            7: "assets/images/gallery/hampi.jpg",
            8: "assets/images/gallery/golden-temple.jpg",
        }
        for g in GalleryImage.query.all():
            if g.id in gallery_map:
                g.url = gallery_map[g.id]
                print(f"Updated GalleryImage #{g.id} ({g.label}) -> {g.url}")

        db.session.commit()
        print("\nAll database records successfully committed!")

if __name__ == "__main__":
    main()
