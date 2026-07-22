import random
from app import app, db, Product

# Kategori dan Templat Makanan
makanan_utama = [
    "Nasi Lemak", "Nasi Goreng", "Mee Goreng", "Bihun Goreng", "Kuey Teow Goreng",
    "Nasi Kandar", "Nasi Kerabu", "Nasi Dagang", "Nasi Tomato", "Nasi Ayam"
]

variasi_makanan = [
    "Ayam Goreng Berempah", "Ayam Redang", "Ayam Masak Merah", "Daging Dendeng",
    "Daging Hitam", "Sotong Sambal", "Udang Petai", "Telur Mata", "Special",
    "Biasa", "Kambing Bakar", "Seafood", "Cendawan", "Cheese"
]

western_menu = [
    "Chicken Chop", "Lamb Chop", "Beef Steak", "Fish & Chips", "Spaghetti Carbonara",
    "Spaghetti Bolognese", "Burger Cheese", "Chicken Burger", "Meatball", "Mac & Cheese"
]

variasi_western = ["Grilled", "Crispy", "Double", "Blackpepper", "Mushroom Sauce", "Spicy"]

minuman_base = [
    "Teh", "Kopi", "Milo", "Nescafe", "Sirap", "Barli", "Limau", "Teh O", "Kopi O", "Horlicks",
    "Jus Epal", "Jus Orange", "Jus Watermelon", "Matcha", "Chocolate", "Bandung"
]

variasi_minuman = ["Ais", "Panas", "Kaw", "Cincau", "Special", "Float", "Laici", "Honey"]

sampingan_dessert = [
    "Karipap", "Pau", "Roti Canai", "Roti Bakar", "Waffle", "Ais Kacang (ABC)",
    "Cendol", "Puding Diraja", "Donut", "French Fries", "Nugget Ayam", "Cheesy Wedges"
]

variasi_dessert = ["Daging", "Ayam", "Kaya", "Coklat", "Cheese", "Durian", "Pulut Hitam", "Special"]

# URL Gambar Unsplash mengikut kategori
IMAGE_URLS = {
    'Makanan Utama': 'https://images.unsplash.com/photo-1626777552726-4a6b54c97e46?w=400',
    'Western': 'https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=400',
    'Minuman': 'https://images.unsplash.com/photo-1517701604599-bb29b565090c?w=400',
    'Sampingan & Dessert': 'https://images.unsplash.com/photo-1563805042-7684c019e1cb?w=400'
}

def generate_300_menu():
    products = []
    seen_names = set()

    # 1. Makanan Utama (~100 item)
    for base in makanan_utama:
        for var in variasi_makanan:
            name = f"{base} {var}"
            if name not in seen_names:
                seen_names.add(name)
                price = round(random.uniform(6.0, 18.0), 2)
                stock = random.randint(20, 100)
                products.append(Product(
                    name=name,
                    category='Makanan Utama',
                    price=price,
                    stock=stock,
                    image_url=IMAGE_URLS['Makanan Utama']
                ))

    # 2. Western (~60 item)
    for base in western_menu:
        for var in variasi_western:
            name = f"{base} {var}"
            if name not in seen_names:
                seen_names.add(name)
                price = round(random.uniform(12.0, 35.0), 2)
                stock = random.randint(15, 60)
                products.append(Product(
                    name=name,
                    category='Western',
                    price=price,
                    stock=stock,
                    image_url=IMAGE_URLS['Western']
                ))

    # 3. Minuman (~100 item)
    for base in minuman_base:
        for var in variasi_minuman:
            name = f"{base} {var}"
            if name not in seen_names:
                seen_names.add(name)
                price = round(random.uniform(2.5, 9.5), 2)
                stock = random.randint(50, 150)
                products.append(Product(
                    name=name,
                    category='Minuman',
                    price=price,
                    stock=stock,
                    image_url=IMAGE_URLS['Minuman']
                ))

    # 4. Sampingan & Dessert (~60 item)
    for base in sampingan_dessert:
        for var in variasi_dessert:
            name = f"{base} {var}"
            if name not in seen_names:
                seen_names.add(name)
                price = round(random.uniform(3.0, 12.0), 2)
                stock = random.randint(30, 80)
                products.append(Product(
                    name=name,
                    category='Sampingan & Dessert',
                    price=price,
                    stock=stock,
                    image_url=IMAGE_URLS['Sampingan & Dessert']
                ))

    return products

if __name__ == '__main__':
    with app.app_context():
        print("Sedang menjana 300+ menu baharu...")
        
        # Jana data
        menu_items = generate_300_menu()
        
        # Masukkan ke dalam SQLite
        db.session.add_all(menu_items)
        db.session.commit()
        
        total_count = Product.query.count()
        print(f"✅ BERJAYA! Total menu dalam pangkalan data sekarang: {total_count} item.")