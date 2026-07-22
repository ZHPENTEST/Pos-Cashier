"""
================================================================================
POS KEDAI - ENTERPRISE BACKEND SYSTEM (app.py)
Versi: 4.0 (Shift Removed - Direct Checkout Ready)
Penerangan: Backend POS lengkap merangkumi Keahlian (Loyalty),
            Kitchen Display System (KDS), Tempahan Meja (Reservations),
            REST APIs untuk Laporan Jualan & Inventori, serta Modul Pembayaran.
================================================================================
"""

import os
import random
import hashlib
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

# ==========================================================================
# 1. APP CONFIGURATION & LOGGING SETUP
# ==========================================================================
app = Flask(__name__)
app.config['SECRET_KEY'] = 'pos-enterprise-secret-key-2026-bobby'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pos_enterprise.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Konfigurasi Logging Terminal
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('POS_Enterprise')

db = SQLAlchemy(app)

# ==========================================================================
# 2. DATABASE MODELS (ORM)
# ==========================================================================

class Product(db.Model):
    """Model Produk dan Inventori Menu"""
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, nullable=False, default=0.0)
    stock = db.Column(db.Integer, default=100)
    image_url = db.Column(db.String(255), default='https://images.unsplash.com/photo-1546069901-ba9599a7e63c')
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'category': self.category,
            'price': self.price,
            'cost_price': self.cost_price,
            'stock': self.stock,
            'image_url': self.image_url,
            'is_active': self.is_active
        }

class Discount(db.Model):
    """Model Promosi dan Kod Diskaun"""
    __tablename__ = 'discounts'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'percentage': self.percentage,
            'active': self.active
        }

class Customer(db.Model):
    """Model Keahlian Pelanggan (Loyalty)"""
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=True)
    points = db.Column(db.Integer, default=0)
    registered_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'phone': self.phone,
            'name': self.name or 'Pelanggan',
            'points': self.points,
            'registered_at': self.registered_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class Transaction(db.Model):
    """Model Utama Transaksi Resit / Pesanan"""
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(30), unique=True, nullable=False)
    customer_phone = db.Column(db.String(20), nullable=True, default='Tanpa Nombor')
    order_type = db.Column(db.String(20), default='DINE_IN')
    
    subtotal = db.Column(db.Float, nullable=False)
    discount_amount = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    cash_received = db.Column(db.Float, default=0.0)
    change_returned = db.Column(db.Float, default=0.0)
    
    payment_method = db.Column(db.String(50), nullable=False)
    payment_status = db.Column(db.String(20), default='COMPLETED')
    cashier_id = db.Column(db.String(50), default='ADMIN')
    shift_id = db.Column(db.Integer, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.now)

class TransactionItem(db.Model):
    """Item Perincian Pesanan (Pivot Table)"""
    __tablename__ = 'transaction_items'
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price_at_time = db.Column(db.Float, nullable=False)

class Reservation(db.Model):
    """Model Tempahan Meja Pelanggan"""
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False)
    pax = db.Column(db.Integer, nullable=False, default=2)
    reservation_time = db.Column(db.DateTime, nullable=False)
    table_no = db.Column(db.String(20), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='CONFIRMED')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'pax': self.pax,
            'reservation_time': self.reservation_time.strftime('%Y-%m-%d %I:%M %p'),
            'table_no': self.table_no or 'Mana-mana',
            'notes': self.notes or '-',
            'status': self.status
        }

# ==========================================================================
# 3. HELPER FUNCTIONS & UTILITIES
# ==========================================================================

def check_and_create_customer(phone, name="Pelanggan"):
    """Sistem pendaftaran automatik pelanggan baharu untuk keahlian"""
    if phone and phone != 'Tanpa Nombor':
        customer = Customer.query.filter_by(phone=phone).first()
        if not customer:
            customer = Customer(phone=phone, name=name)
            db.session.add(customer)
            db.session.commit()
            logger.info(f"Keahlian baharu didaftarkan: {phone}")
        return customer
    return None

def get_cart_data():
    """Mengira jumlah harga, diskaun, dan item dalam bakul pesanan (Session)"""
    if 'cart' not in session:
        session['cart'] = {
            'items': {},
            'discount_code': None,
            'discount_percentage': 0.0
        }
    
    cart = session['cart']
    items_list = []
    subtotal = 0.0

    for p_id, item_data in cart['items'].items():
        item_total = item_data['price'] * item_data['quantity']
        subtotal += item_total
        items_list.append({
            'id': p_id,
            'name': item_data['name'],
            'price': item_data['price'],
            'quantity': item_data['quantity'],
            'total': item_total
        })

    discount_amount = (subtotal * (cart['discount_percentage'] / 100.0))
    final_total = max(0.0, subtotal - discount_amount)

    return {
        'cart_items': items_list,
        'subtotal': subtotal,
        'discount_code': cart['discount_code'],
        'discount_percentage': cart['discount_percentage'],
        'discount_amount': discount_amount,
        'final_total': final_total
    }

# ==========================================================================
# 4. MAIN POS INTERFACE & CART LOGIC
# ==========================================================================

@app.route('/')
def index():
    # 1. Ambil senarai produk dari database
    products = Product.query.filter_by(is_active=True).all()

    # 2. Ambil senarai unik kategori produk
    categories = list(set([p.category for p in products if p.category]))

    # 3. Dapatkan data bakul pesanan
    cart_data = get_cart_data()

    # 4. Render paparan utama terus tanpa sebarang semakan syif
    return render_template(
        'index.html',
        products=products,
        categories=categories,
        cart=cart_data
    )

@app.route('/cart/add', methods=['POST'])
def add_to_cart():
    """Menambah produk ke dalam bakul pesanan"""
    data = request.get_json()
    product_id = str(data.get('product_id'))
    
    product = Product.query.get(product_id)
    if not product or not product.is_active:
        return jsonify({'success': False, 'message': 'Produk tidak wujud atau tidak aktif.'}), 404

    if 'cart' not in session:
        session['cart'] = {'items': {}, 'discount_code': None, 'discount_percentage': 0.0}

    cart = session['cart']
    current_qty = cart['items'].get(product_id, {}).get('quantity', 0)

    if current_qty + 1 > product.stock:
        return jsonify({'success': False, 'message': f'Stok terhad! Baki stok: {product.stock}'})

    if product_id in cart['items']:
        cart['items'][product_id]['quantity'] += 1
    else:
        cart['items'][product_id] = {
            'name': product.name,
            'price': product.price,
            'quantity': 1
        }

    session.modified = True
    cart_data = get_cart_data()
    cart_html = render_template('cart_sidebar.html', cart=cart_data)

    return jsonify({'success': True, 'cart_html': cart_html})

@app.route('/cart/update', methods=['POST'])
def update_cart():
    """Mengemas kini kuantiti item dalam bakul pesanan"""
    data = request.get_json()
    product_id = str(data.get('product_id'))
    action = data.get('action')

    if 'cart' in session and product_id in session['cart']['items']:
        cart = session['cart']
        if action == 'increase':
            product = Product.query.get(product_id)
            if product and cart['items'][product_id]['quantity'] < product.stock:
                cart['items'][product_id]['quantity'] += 1
        elif action == 'decrease':
            cart['items'][product_id]['quantity'] -= 1
            if cart['items'][product_id]['quantity'] <= 0:
                del cart['items'][product_id]
        elif action == 'remove':
            del cart['items'][product_id]

        session.modified = True

    cart_data = get_cart_data()
    cart_html = render_template('cart_sidebar.html', cart=cart_data)
    return jsonify({'success': True, 'cart_html': cart_html})

@app.route('/cart/apply_discount', methods=['POST'])
def apply_discount():
    """Menggunakan kod diskaun pada bakul pesanan"""
    data = request.get_json()
    code = data.get('code', '').strip().upper()

    discount = Discount.query.filter_by(code=code, active=True).first()
    if 'cart' not in session:
        session['cart'] = {'items': {}, 'discount_code': None, 'discount_percentage': 0.0}

    if discount:
        session['cart']['discount_code'] = discount.code
        session['cart']['discount_percentage'] = discount.percentage
        session.modified = True
        cart_data = get_cart_data()
        cart_html = render_template('cart_sidebar.html', cart=cart_data)
        return jsonify({'success': True, 'message': f'Diskaun {discount.percentage}% digunakan!', 'cart_html': cart_html})
    else:
        return jsonify({'success': False, 'message': 'Kod diskaun tidak sah atau telah tamat tempoh.'})

# ==========================================================================
# 5. OMNI-CHANNEL CHECKOUT SYSTEM (NFC, CASH, ONLINE BANKING)
# ==========================================================================

def process_checkout(payment_method, customer_phone, order_type, cash_received=0.0):
    """Enjin pemprosesan transaksi utama"""
    cart_data = get_cart_data()
    if not cart_data['cart_items']:
        return {'success': False, 'message': 'Bakul pesanan kosong.'}

    order_id = f"TRX-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(10, 99)}"
    final_total = cart_data['final_total']
    change_returned = max(0.0, cash_received - final_total) if payment_method == 'TUNAI' else 0.0

    # 1. Simpan Transaksi Utama (Tanpa perlu shift_id)
    transaction = Transaction(
        order_id=order_id,
        customer_phone=customer_phone,
        order_type=order_type,
        subtotal=cart_data['subtotal'],
        discount_amount=cart_data['discount_amount'],
        total_amount=final_total,
        cash_received=cash_received,
        change_returned=change_returned,
        payment_method=payment_method,
        payment_status='COMPLETED',
        shift_id=None
    )
    db.session.add(transaction)
    db.session.flush()

    # 2. Kemas Kini Stok & Simpan Item Transaksi
    points_earned = 0
    for item in cart_data['cart_items']:
        product = Product.query.get(item['id'])
        if product:
            product.stock = max(0, product.stock - item['quantity'])
            
            trx_item = TransactionItem(
                transaction_id=transaction.id,
                product_id=product.id,
                quantity=item['quantity'],
                price_at_time=item['price']
            )
            db.session.add(trx_item)
            points_earned += int(item['total'])

    # 3. Kemas Kini Mata Ganjaran Pelanggan
    customer = check_and_create_customer(customer_phone)
    if customer:
        customer.points += points_earned

    db.session.commit()
    logger.info(f"Transaksi Berjaya: {order_id} | Jumlah: RM{final_total} | Kaedah: {payment_method}")

    # Kosongkan Bakul
    session['cart'] = {'items': {}, 'discount_code': None, 'discount_percentage': 0.0}
    session.modified = True

    return {'success': True, 'order_id': order_id, 'total': final_total, 'change': change_returned}

@app.route('/checkout/nfc', methods=['POST'])
def checkout_nfc():
    """Route pembayaran Tap NFC"""
    data = request.get_json()
    return jsonify(process_checkout('NFC Tap Kad', data.get('customer_phone'), data.get('order_type')))

@app.route('/checkout/cash', methods=['POST'])
def checkout_cash():
    """Route pembayaran Tunai"""
    data = request.get_json()
    cash_received = float(data.get('cash_received', 0.0))
    return jsonify(process_checkout('TUNAI', data.get('customer_phone'), data.get('order_type'), cash_received))

@app.route('/checkout/fake_gateway', methods=['POST'])
def checkout_fake_gateway():
    """Route pembayaran Online Banking (Mock)"""
    data = request.get_json()
    res = process_checkout('Online Banking', data.get('customer_phone'), data.get('order_type'))
    if res['success']:
        return jsonify({'success': True, 'payment_url': url_for('index')})
    return jsonify(res), 400

# ==========================================================================
# 6. INVENTORY & RESTOCK API
# ==========================================================================

@app.route('/api/inventory/low_stock', methods=['GET'])
def api_low_stock():
    """Mendapatkan senarai produk stok rendah (< 20 unit)"""
    low_stock_items = Product.query.filter(Product.stock < 20, Product.is_active == True).all()
    data = [p.to_dict() for p in low_stock_items]
    return jsonify({'success': True, 'count': len(data), 'items': data})

@app.route('/api/inventory/restock', methods=['POST'])
def api_restock():
    """API penambahan stok produk"""
    data = request.get_json()
    product_id = data.get('product_id')
    qty_added = int(data.get('quantity', 0))

    product = Product.query.get(product_id)
    if product and qty_added > 0:
        product.stock += qty_added
        db.session.commit()
        return jsonify({'success': True, 'new_stock': product.stock, 'message': 'Stok berjaya ditambah.'})
    
    return jsonify({'success': False, 'message': 'Produk tidak dijumpai atau kuantiti tidak sah.'}), 400

# ==========================================================================
# 7. SALES REPORTING API (DATA ANALYTICS)
# ==========================================================================

@app.route('/api/reports/daily', methods=['GET'])
def api_daily_report():
    """Laporan ringkasan jualan harian"""
    today = datetime.now().date()
    
    total_sales = db.session.query(func.sum(Transaction.total_amount)).filter(
        func.date(Transaction.created_at) == today
    ).scalar() or 0.0

    payment_breakdown = db.session.query(
        Transaction.payment_method, func.sum(Transaction.total_amount)
    ).filter(func.date(Transaction.created_at) == today).group_by(Transaction.payment_method).all()

    breakdown_dict = {method: float(total) for method, total in payment_breakdown}

    return jsonify({
        'success': True,
        'date': str(today),
        'total_sales': float(total_sales),
        'breakdown': breakdown_dict
    })

# ==========================================================================
# 8. KITCHEN DISPLAY SYSTEM (KDS)
# ==========================================================================

@app.route('/kitchen')
def kitchen_display():
    """Antaramuka Skrin Dapur"""
    return render_template('kitchen.html')

@app.route('/api/kitchen/orders')
def api_kitchen_orders():
    """API memaparkan pesanan aktif (PENDING / PREPARING) untuk dapur"""
    time_threshold = datetime.now() - timedelta(hours=12)
    transactions = Transaction.query.filter(
        Transaction.payment_status == 'COMPLETED',
        Transaction.created_at >= time_threshold
    ).order_by(Transaction.created_at.asc()).all()
    
    orders_data = []
    for trx in transactions:
        # Ambil item-item makanan dalam pesanan ini
        items = TransactionItem.query.filter_by(transaction_id=trx.id).all()
        item_list = []
        for item in items:
            product = Product.query.get(item.product_id)
            if product:
                item_list.append({
                    'name': product.name,
                    'quantity': item.quantity
                })

        orders_data.append({
            'id': trx.id,
            'order_id': trx.order_id,
            'customer_phone': trx.customer_phone,
            'order_type': trx.order_type,
            'created_at': trx.created_at.strftime('%I:%M %p') if trx.created_at else '-',
            'payment_method': trx.payment_method,
            'items': item_list
        })
        
    return jsonify({'success': True, 'orders': orders_data})

@app.route('/api/kitchen/complete/<int:trx_id>', methods=['POST'])
def api_complete_kitchen_order(trx_id):
    """API untuk menandakan pesanan telah siap dimasak oleh dapur"""
    trx = Transaction.query.get(trx_id)
    if trx:
        # Tandakan sebagai KITCHEN_DONE supaya tak keluar lagi kat skrin dapur
        trx.payment_status = 'KITCHEN_DONE'
        db.session.commit()
        return jsonify({'success': True, 'message': 'Pesanan berjaya disiapkan!'})
    return jsonify({'success': False, 'message': 'Pesanan tidak dijumpai.'}), 404

# ==========================================================================
# 9. RESERVATION SYSTEM (TEMPAHAN MEJA)
# ==========================================================================

@app.route('/reservations', methods=['GET', 'POST'])
def reservations():
    """Modul pendaftaran dan paparan tempahan meja"""
    if request.method == 'POST':
        try:
            data = request.get_json() if request.is_json else request.form
            res_datetime = datetime.strptime(data.get('reservation_time'), '%Y-%m-%dT%H:%M')

            new_res = Reservation(
                customer_name=data.get('customer_name'),
                customer_phone=data.get('customer_phone'),
                pax=int(data.get('pax', 2)),
                reservation_time=res_datetime,
                table_no=data.get('table_no'),
                notes=data.get('notes')
            )
            db.session.add(new_res)
            db.session.commit()

            if request.is_json:
                return jsonify({'success': True, 'message': 'Tempahan berjaya disimpan!'})
            return redirect(url_for('reservations'))

        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 400

    active_reservations = Reservation.query.order_by(Reservation.reservation_time.asc()).all()
    return render_template('reservations.html', reservations=active_reservations)

@app.route('/reservations/status/<int:res_id>', methods=['POST'])
def update_reservation_status(res_id):
    """Kemas kini status tempahan pelanggan"""
    res = Reservation.query.get_or_404(res_id)
    new_status = request.get_json().get('status')
    
    if new_status in ['CONFIRMED', 'SEATED', 'CANCELLED']:
        res.status = new_status
        db.session.commit()
        return jsonify({'success': True, 'message': f'Status ditukar ke {new_status}'})
    
    return jsonify({'success': False, 'message': 'Status tidak sah'}), 400

# ==========================================================================
# 10. SECRET ADMIN GATEWAY (SECURITY & ROUTE ALIASES)
# ==========================================================================

ADMIN_PASSWORD_HASH = hashlib.sha256('admin123'.encode()).hexdigest()

@app.route('/secret-gateway-login', methods=['GET', 'POST'])
def secret_admin_login():
    """Log masuk pentadbir sistem"""
    if request.method == 'POST':
        input_hash = hashlib.sha256(request.form.get('password', '').encode()).hexdigest()
        if input_hash == ADMIN_PASSWORD_HASH:
            session['is_admin'] = True
            flash('Berjaya log masuk Pentadbir!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Kunci akses tidak sah!', 'danger')
    return render_template('admin_login.html')

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login_page():
    return secret_admin_login()

# ==========================================================================
# 11. DATABASE SEEDER (AUTO-INITIALIZATION)
# ==========================================================================

def seed_database():
    """Bina pangkalan data & kemaskini menu konsep Kafe (Pastry Espress)"""
    with app.app_context():
        db.create_all()

        # Seed Diskaun
        if not Discount.query.first():
            db.session.add(Discount(code='VIP10', percentage=10.0))
            db.session.add(Discount(code='STAFF50', percentage=50.0))

        # Re-seed Menu Kafe Sebenar
        if Product.query.count() == 0:
            logger.info("Memulakan Seeding Menu Kafe Pastry Espress...")
            
            cafe_menu = [
                # --- PASTRY ESPRESS ---
                {"code": "PST-001", "name": "Apple & Orange Cake della Nonna", "category": "Pastry Espress", "price": 14.50, "image_url": "https://images.unsplash.com/photo-1535141192574-5d4897c13136?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-002", "name": "Orange & Chocolate Biscuit", "category": "Pastry Espress", "price": 13.50, "image_url": "https://images.unsplash.com/photo-1558961363-fa8fdf82db35?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-003", "name": "CAPITANO Butter Biscuit", "category": "Pastry Espress", "price": 13.50, "image_url": "https://images.unsplash.com/photo-1590080875515-8a3a8dc5735e?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-004", "name": "Lemon & Cinnamon Biscuit", "category": "Pastry Espress", "price": 13.50, "image_url": "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-005", "name": "Cannoli Chantilly Cream", "category": "Pastry Espress", "price": 12.50, "image_url": "https://images.unsplash.com/photo-1623334044303-241021148842?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-006", "name": "Banana & Chocolate Cake", "category": "Pastry Espress", "price": 14.50, "image_url": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-007", "name": "Chocolate Salami", "category": "Pastry Espress", "price": 18.00, "image_url": "https://images.unsplash.com/photo-1541781774459-bb2af2f05b55?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-008", "name": "Ricotta Peach Puff", "category": "Pastry Espress", "price": 14.50, "image_url": "https://images.unsplash.com/photo-1612203985729-70726954388c?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-009", "name": "Lovely Chocolate Souffle", "category": "Pastry Espress", "price": 22.00, "image_url": "https://images.unsplash.com/photo-1579372786545-d24232daf58c?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-010", "name": "Tiramisu", "category": "Pastry Espress", "price": 22.00, "image_url": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-011", "name": "Tiramisu with Whiskey Cream", "category": "Pastry Espress", "price": 28.00, "image_url": "https://images.unsplash.com/photo-1586040140378-b5634cb4c8fc?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-012", "name": "Artisanal Gelato Cups (per scoop)", "category": "Pastry Espress", "price": 14.00, "image_url": "https://images.unsplash.com/photo-1567206563064-6f60f4078b57?auto=format&fit=crop&w=500&q=80"},
                {"code": "PST-013", "name": "CAPITANO Affogato al Caffe", "category": "Pastry Espress", "price": 19.00, "image_url": "https://images.unsplash.com/photo-1592663527359-cf6642f54cff?auto=format&fit=crop&w=500&q=80"},

                # --- ESPRESSO BASED COFFEE ---
                {"code": "COF-001", "name": "Espresso (Single)", "category": "Espresso Based Coffee", "price": 7.00, "image_url": "https://images.unsplash.com/photo-1510591509098-f4fdc6d0ff04?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-002", "name": "Espresso (Double)", "category": "Espresso Based Coffee", "price": 8.50, "image_url": "https://images.unsplash.com/photo-1510591509098-f4fdc6d0ff04?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-003", "name": "Espresso Macchiato (Hot)", "category": "Espresso Based Coffee", "price": 8.00, "image_url": "https://images.unsplash.com/photo-1485808191679-5f86510681a2?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-004", "name": "Americano / Long Black (Hot)", "category": "Espresso Based Coffee", "price": 11.50, "image_url": "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-005", "name": "Americano / Long Black (Cold)", "category": "Espresso Based Coffee", "price": 12.50, "image_url": "https://images.unsplash.com/photo-1517701604599-bb29b565090c?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-006", "name": "Caffè Latte (Hot)", "category": "Espresso Based Coffee", "price": 12.50, "image_url": "https://images.unsplash.com/photo-1534778101976-62847782c213?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-007", "name": "Caffè Latte (Cold)", "category": "Espresso Based Coffee", "price": 13.50, "image_url": "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-008", "name": "Flat White", "category": "Espresso Based Coffee", "price": 12.00, "image_url": "https://images.unsplash.com/photo-1577968897966-3d4325b36b61?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-009", "name": "Cappuccino (Hot)", "category": "Espresso Based Coffee", "price": 12.50, "image_url": "https://images.unsplash.com/photo-1572442388796-11668a67e53d?auto=format&fit=crop&w=500&q=80"},
                {"code": "COF-010", "name": "Mocha (Hot)", "category": "Espresso Based Coffee", "price": 13.50, "image_url": "https://images.unsplash.com/photo-1578314675249-a6910f80cc4e?auto=format&fit=crop&w=500&q=80"},

                # --- CHOCOLATE & MATCHA ---
                {"code": "DRK-001", "name": "Cioccolata (Hot)", "category": "Chocolate & Matcha", "price": 14.50, "image_url": "https://images.unsplash.com/photo-1542990253-0d0f5be5f0ed?auto=format&fit=crop&w=500&q=80"},
                {"code": "DRK-002", "name": "Babyccino", "category": "Chocolate & Matcha", "price": 9.50, "image_url": "https://images.unsplash.com/photo-1517256064527-09c73fc73e38?auto=format&fit=crop&w=500&q=80"},
                {"code": "DRK-003", "name": "Matcha Latte (Hot)", "category": "Chocolate & Matcha", "price": 13.50, "image_url": "https://images.unsplash.com/photo-1536256263959-770b48d82b0a?auto=format&fit=crop&w=500&q=80"},
                {"code": "DRK-004", "name": "Matcha Latte (Cold)", "category": "Chocolate & Matcha", "price": 14.50, "image_url": "https://images.unsplash.com/photo-1536256263959-770b48d82b0a?auto=format&fit=crop&w=500&q=80"},

                # --- SPECIALITY DRINKS & OTHERS ---
                {"code": "SPC-001", "name": "Caffe Shakerato", "category": "Speciality Drink", "price": 15.00, "image_url": "https://images.unsplash.com/photo-1517701604599-bb29b565090c?auto=format&fit=crop&w=500&q=80"},
                {"code": "SPC-002", "name": "Virgin Mojito", "category": "Speciality Drink", "price": 12.00, "image_url": "https://images.unsplash.com/photo-1551024709-8f23befc6f87?auto=format&fit=crop&w=500&q=80"},

                # --- TEA & COLD DRINKS ---
                {"code": "TEA-001", "name": "Earl Grey Tea", "category": "Tea & Drinks", "price": 10.00, "image_url": "https://images.unsplash.com/photo-1576092768241-dec231879fc3?auto=format&fit=crop&w=500&q=80"},
                {"code": "TEA-002", "name": "Chamomile Tea", "category": "Tea & Drinks", "price": 10.00, "image_url": "https://images.unsplash.com/photo-1597481499750-3e6b22637e12?auto=format&fit=crop&w=500&q=80"},
                {"code": "BEV-001", "name": "Coke / Coke Zero", "category": "Tea & Drinks", "price": 9.90, "image_url": "https://images.unsplash.com/photo-1622483767028-3f66f32aef97?auto=format&fit=crop&w=500&q=80"},
                {"code": "BEV-002", "name": "San Pellegrino Aranciata", "category": "Tea & Drinks", "price": 10.90, "image_url": "https://images.unsplash.com/photo-1625772299848-391b6a87d7b3?auto=format&fit=crop&w=500&q=80"},
                {"code": "BEV-003", "name": "Fresh Orange Juice", "category": "Tea & Drinks", "price": 13.90, "image_url": "https://images.unsplash.com/photo-1613478223719-2ab802602423?auto=format&fit=crop&w=500&q=80"},
                {"code": "BEV-004", "name": "Sparkling Italian Water Sole (0.33L)", "category": "Tea & Drinks", "price": 10.00, "image_url": "https://images.unsplash.com/photo-1560023907-5f313c86344c?auto=format&fit=crop&w=500&q=80"},
            ]

            for item in cafe_menu:
                prod = Product(
                    code=item["code"],
                    name=item["name"],
                    category=item["category"],
                    price=item["price"],
                    cost_price=round(item["price"] * 0.4, 2),
                    stock=50,
                    image_url=item["image_url"]
                )
                db.session.add(prod)

            db.session.commit()
            logger.info("Seeding Pangkalan Data Kafe Selesai!")

# ==========================================================================
# 12. SERVER RUNNER
# ==========================================================================

if __name__ == '__main__':
    seed_database()
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)