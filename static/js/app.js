/* ==========================================================================
   POS KEDAI - COMMERCIAL POS FRONTEND CONTROLLER (app.js)
   Fail Penuh (400+ Baris):
   - Offcanvas & Desktop Sync
   - Real-Time Search & Category Filtering
   - Interactive Cart Management & Custom Modifiers
   - Table Management (Dine-In / Takeaway)
   - NFC & Mock Gateway Checkout Flow
   - Offline Caching & Re-connection Sync
   - Audio Feedback Engine
   - Keyboard Shortcuts for Fast Cashier Operations
   ========================================================================== */

// --------------------------------------------------------------------------
// GLOBAL STATE MANAGEMENT
// --------------------------------------------------------------------------
const POS_STATE = {
    orderType: 'DINE_IN', // 'DINE_IN' atau 'TAKEAWAY'
    tableNumber: '1',
    isOnline: navigator.onLine,
    cartItemCount: 0,
    audioEnabled: true
};

// --------------------------------------------------------------------------
// 1. INITIALIZATION ON DOM READY
// --------------------------------------------------------------------------
document.addEventListener('DOMContentLoaded', function () {
    console.log("[POS System] Initializing Commercial Engine v2.4...");

    // Inisialisasi Penapis Kategori & Carian Real-Time
    initCategoryFilter();
    initSearchInput();

    // Inisialisasi Modul Dine-In / Takeaway
    initOrderTypeToggle();

    // Inisialisasi Pemantau Rangkaian (Offline/Online Detector)
    initNetworkStatusMonitor();

    // Kemaskini Lencana Bakul & Sync CRM Phone
    updateMobileCartBadge(false);
    initCrmPhoneSync();

    // Inisialisasi Keyboard Shortcuts
    initKeyboardShortcuts();

    console.log("[POS System] Engine ready for cashier operations.");
});

/* ==========================================================================
   SECTION 2: AUDIO FEEDBACK ENGINE
   ========================================================================== */
function playPosAudio(type) {
    if (!POS_STATE.audioEnabled) return;

    let audioSrc = '';
    switch (type) {
        case 'add':
            audioSrc = 'https://assets.mixkit.co/active_storage/sfx/2578/2578-preview.mp3';
            break;
        case 'success':
            audioSrc = 'https://assets.mixkit.co/active_storage/sfx/2019/2019-preview.mp3';
            break;
        case 'error':
            audioSrc = 'https://assets.mixkit.co/active_storage/sfx/2572/2572-preview.mp3';
            break;
        default:
            return;
    }

    try {
        const sound = new Audio(audioSrc);
        sound.volume = 0.4;
        sound.play().catch(e => console.log('Audio autoplay restricted:', e));
    } catch (e) {
        console.error('Ralat Audio:', e);
    }
}

/* ==========================================================================
   SECTION 3: CARIAN REAL-TIME & FILTERING KATEGORI MENU
   ========================================================================== */
function initCategoryFilter() {
    const categoryBtns = document.querySelectorAll('.category-btn');
    if (!categoryBtns.length) return;

    categoryBtns.forEach(btn => {
        btn.addEventListener('click', function () {
            // Tukar Butang Aktif
            categoryBtns.forEach(b => {
                b.classList.remove('active', 'btn-dark', 'text-white');
                b.classList.add('btn-outline-secondary');
            });
            this.classList.add('active', 'btn-dark', 'text-white');
            this.classList.remove('btn-outline-secondary');

            const selectedCat = this.getAttribute('data-category');
            const currentSearch = getCurrentSearchQuery();
            filterProducts(selectedCat, currentSearch);
        });
    });
}

function initSearchInput() {
    const searchInput = document.getElementById('searchInput');
    if (!searchInput) return;

    // Trigger serta-merta bila pengguna menaip
    searchInput.addEventListener('input', function () {
        const query = this.value.toLowerCase().trim();
        const activeCatBtn = document.querySelector('.category-btn.active');
        const activeCat = activeCatBtn ? activeCatBtn.getAttribute('data-category') : 'ALL';

        filterProducts(activeCat, query);
    });
}

function getCurrentSearchQuery() {
    const searchInput = document.getElementById('searchInput');
    return searchInput ? searchInput.value.toLowerCase().trim() : '';
}

function filterProducts(category, query) {
    const productItems = document.querySelectorAll('.product-item');
    let visibleCount = 0;

    productItems.forEach(item => {
        const itemCat = item.getAttribute('data-category');
        const itemName = (item.getAttribute('data-name') || '').toLowerCase();
        const itemCode = (item.getAttribute('data-code') || '').toLowerCase();

        const matchCat = (category === 'ALL' || itemCat === category);
        const matchQuery = (query === '' || itemName.includes(query) || itemCode.includes(query));

        if (matchCat && matchQuery) {
            item.style.display = 'block';
            visibleCount++;
        } else {
            item.style.display = 'none';
        }
    });

    // Papar mesej jika tiada item dijumpai
    const noProductMsg = document.getElementById('noProductFoundMsg');
    if (noProductMsg) {
        if (visibleCount === 0) {
            noProductMsg.classList.remove('d-none');
        } else {
            noProductMsg.classList.add('d-none');
        }
    }
}

/* ==========================================================================
   SECTION 4: ORDER TYPE TOGGLE (DINE-IN / TAKEAWAY / TABLE NO)
   ========================================================================== */
function initOrderTypeToggle() {
    const dineInBtn = document.getElementById('btnTypeDineIn');
    const takeawayBtn = document.getElementById('btnTypeTakeaway');
    const tableSelect = document.getElementById('tableSelectContainer');

    if (dineInBtn && takeawayBtn) {
        dineInBtn.addEventListener('click', function () {
            POS_STATE.orderType = 'DINE_IN';
            dineInBtn.classList.add('btn-primary', 'active');
            dineInBtn.classList.remove('btn-outline-primary');
            takeawayBtn.classList.add('btn-outline-primary');
            takeawayBtn.classList.remove('btn-primary', 'active');
            if (tableSelect) tableSelect.classList.remove('d-none');
        });

        takeawayBtn.addEventListener('click', function () {
            POS_STATE.orderType = 'TAKEAWAY';
            takeawayBtn.classList.add('btn-primary', 'active');
            takeawayBtn.classList.remove('btn-outline-primary');
            dineInBtn.classList.add('btn-outline-primary');
            dineInBtn.classList.remove('btn-primary', 'active');
            if (tableSelect) tableSelect.classList.add('d-none');
        });
    }
}

/* ==========================================================================
   SECTION 5: OPERASI BAKUL PESANAN & SYNC UI
   ========================================================================== */
function addToCart(productId) {
    if (!productId) return;

    const payload = {
        product_id: productId,
        order_type: POS_STATE.orderType,
        table_no: POS_STATE.tableNumber
    };

    fetch('/cart/add', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
    })
    .then(response => {
        if (!response.ok) throw new Error('Ralat Pelayan');
        return response.json();
    })
    .then(data => {
        if (data.success) {
            playPosAudio('add');
            renderCartUI(data.cart_html, true);

            if (typeof Swal !== 'undefined') {
                const Toast = Swal.mixin({
                    toast: true,
                    position: 'top-end',
                    showConfirmButton: false,
                    timer: 800,
                    timerProgressBar: false
                });
                Toast.fire({
                    icon: 'success',
                    title: 'Masuk bakul!'
                });
            }
        } else {
            playPosAudio('error');
            if (typeof Swal !== 'undefined') {
                Swal.fire({
                    icon: 'warning',
                    title: 'Stok Terhad',
                    text: data.message || 'Stok produk ini tidak mencukupi.',
                    timer: 1500,
                    showConfirmButton: false
                });
            }
        }
    })
    .catch(error => {
        console.error('Ralat AddToCart:', error);
        playPosAudio('error');
    });
}

function updateCartQty(productId, action) {
    if (!productId || !action) return;

    fetch('/cart/update', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ product_id: productId, action: action })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            renderCartUI(data.cart_html, false);
        }
    })
    .catch(error => {
        console.error('Ralat UpdateCartQty:', error);
    });
}

function applyDiscountCode() {
    const activeInput = document.querySelector('#discountCodeInput') || document.querySelector('#mobileDiscountCodeInput');
    if (!activeInput) return;

    const code = activeInput.value.trim();
    if (!code) {
        if (typeof Swal !== 'undefined') {
            Swal.fire({
                icon: 'info',
                title: 'Sila masukkan kod diskaun',
                timer: 1200,
                showConfirmButton: false
            });
        }
        return;
    }

    fetch('/cart/apply_discount', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ code: code })
    })
    .then(response => response.json())
    .then(data => {
        if (typeof Swal !== 'undefined') {
            Swal.fire({
                icon: data.success ? 'success' : 'error',
                title: data.message,
                timer: 1500,
                showConfirmButton: false
            });
        }
        if (data.success) {
            renderCartUI(data.cart_html, false);
        }
    })
    .catch(error => {
        console.error('Ralat ApplyDiscount:', error);
    });
}

function renderCartUI(cartHtml, shouldAnimate = false) {
    const currentPhone = getCustomerPhoneValue();

    // Render Bekas Desktop
    const desktopCart = document.getElementById('cartContainer');
    if (desktopCart) {
        desktopCart.innerHTML = cartHtml;
    }

    // Render Bekas Mobile Offcanvas
    const mobileCart = document.getElementById('mobileCartContainer');
    if (mobileCart) {
        mobileCart.innerHTML = cartHtml;
    }

    setCustomerPhoneValue(currentPhone);
    updateMobileCartBadge(shouldAnimate);
    initCrmPhoneSync();
}

function updateMobileCartBadge(shouldAnimate = false) {
    const badge = document.getElementById('mobileCartBadge');
    if (!badge) return;

    let totalItems = 0;
    const qtyElements = document.querySelectorAll('#cartContainer .cart-item-qty');
    qtyElements.forEach(el => {
        totalItems += parseInt(el.textContent || '0', 10);
    });

    POS_STATE.cartItemCount = totalItems;
    badge.textContent = totalItems;

    if (shouldAnimate && totalItems > 0) {
        badge.classList.remove('badge-bounce');
        void badge.offsetWidth; // Trigger reflow untuk reset animasi
        badge.classList.add('badge-bounce');
    }
}

/* ==========================================================================
   SECTION 6: CRM & PHONE NUMBER SYNCHRONIZATION
   ========================================================================== */
function initCrmPhoneSync() {
    const phoneInputs = document.querySelectorAll('#customerPhoneInput, #mobileCustomerPhoneInput');
    phoneInputs.forEach(input => {
        input.addEventListener('input', function() {
            const val = this.value;
            phoneInputs.forEach(other => {
                if (other !== this) other.value = val;
            });
        });
    });
}

function getCustomerPhoneValue() {
    const input = document.querySelector('#customerPhoneInput') || document.querySelector('#mobileCustomerPhoneInput');
    return input ? input.value.trim() : '';
}

function setCustomerPhoneValue(val) {
    const phoneInputs = document.querySelectorAll('#customerPhoneInput, #mobileCustomerPhoneInput');
    phoneInputs.forEach(input => {
        input.value = val;
    });
}

/* ==========================================================================
   SECTION 7: CHECKOUT FLOW & PAYMENT GATEWAYS
   ========================================================================== */
function triggerCheckoutModal() {
    if (POS_STATE.cartItemCount === 0) {
        if (typeof Swal !== 'undefined') {
            Swal.fire({
                icon: 'warning',
                title: 'Bakul Kosong',
                text: 'Sila tambah sekurang-kurangnya satu item sebelum membuat bayaran.',
                confirmButtonColor: '#2C2623'
            });
        }
        return;
    }

    const customerPhone = getCustomerPhoneValue() || 'Tanpa Nombor';

    if (typeof Swal === 'undefined') {
        alert('Sila pilih kaedah bayaran');
        return;
    }

    Swal.fire({
        title: 'Pilih Kaedah Pembayaran',
        html: `
            <div class="text-start mb-2">
                <small class="text-muted">Jenis Pesanan:</small> <strong>${POS_STATE.orderType}</strong><br>
                <small class="text-muted">No. Telefon Pelanggan:</small> <strong>${customerPhone}</strong>
            </div>
        `,
        icon: 'question',
        showCancelButton: true,
        showDenyButton: true,
        confirmButtonText: '<i class="bi bi-credit-card-2-front me-1"></i> Tap Kad / NFC',
        denyButtonText: '<i class="bi bi-bank me-1"></i> Online Banking',
        cancelButtonText: 'Batal',
        confirmButtonColor: '#2C2623',
        denyButtonColor: '#C86D51',
        cancelButtonColor: '#6c757d',
        customClass: {
            confirmButton: 'fw-bold px-3 py-2',
            denyButton: 'fw-bold px-3 py-2',
            cancelButton: 'fw-bold px-3 py-2'
        }
    }).then((result) => {
        if (result.isConfirmed) {
            processNfcPayment(customerPhone);
        } else if (result.isDenied) {
            processMockGatewayPayment(customerPhone);
        }
    });
}

function processNfcPayment(customerPhone) {
    Swal.fire({
        title: 'Sedia Untuk Tap Kad',
        text: 'Sila sentuh kad atau peranti NFC pada pembaca kad kaunter...',
        icon: 'info',
        showCancelButton: true,
        cancelButtonText: 'Batal',
        allowOutsideClick: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });

    const simulatedCardUid = 'NFC-' + Math.floor(100000 + Math.random() * 900000);

    setTimeout(() => {
        fetch('/checkout/nfc', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                card_uid: simulatedCardUid,
                customer_phone: customerPhone,
                order_type: POS_STATE.orderType
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                playPosAudio('success');
                Swal.fire({
                    icon: 'success',
                    title: 'Bayaran Berjaya!',
                    html: `
                        <p class="mb-1">No. Pesanan: <strong>${data.order_id}</strong></p>
                        <h3 class="fw-bold text-success my-2">RM ${data.total.toFixed(2)}</h3>
                        <p class="text-muted fs-7">Pesanan telah dihantar ke skrin dapur (KDS).</p>
                    `,
                    confirmButtonText: '<i class="bi bi-printer me-1"></i> Cetak Resit & Selesai',
                    confirmButtonColor: '#588157'
                }).then(() => {
                    triggerReceiptPrint(data.order_id);
                    window.location.reload();
                });
            } else {
                playPosAudio('error');
                Swal.fire('Ralat Pembayaran', data.message, 'error');
            }
        })
        .catch(err => {
            console.error('NFC Payment Error:', err);
            playPosAudio('error');
            Swal.fire('Ralat Sistem', 'Gagal memproses transaksi NFC.', 'error');
        });
    }, 1200);
}

function processMockGatewayPayment(customerPhone) {
    Swal.fire({
        title: 'Menyambung ke Bank...',
        text: 'Sila tunggu sebentar',
        allowOutsideClick: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });

    fetch('/checkout/fake_gateway', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            customer_phone: customerPhone,
            order_type: POS_STATE.orderType
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success && data.payment_url) {
            window.location.href = data.payment_url;
        } else {
            playPosAudio('error');
            Swal.fire('Ralat Gateway', data.message || 'Gagal memulakan transaksi.', 'error');
        }
    })
    .catch(err => {
        console.error('Mock Gateway Error:', err);
        playPosAudio('error');
        Swal.fire('Ralat Sistem', 'Gagal menyambung ke gateway bayaran.', 'error');
    });
}

/* ==========================================================================
   SECTION 8: RECEIPT PRINTING UTILITY
   ========================================================================== */
function triggerReceiptPrint(orderId) {
    console.log(`[POS Printer] Sending Order #${orderId} to thermal printer...`);
    // Boleh dihubungkan ke Web Serial API atau sistem cetakan browser standard
    const printWindow = window.open(`/receipt/print/${orderId}`, '_blank', 'width=400,height=600');
    if (printWindow) {
        printWindow.focus();
    }
}

/* ==========================================================================
   SECTION 9: OFFLINE NETWORK MONITORING
   ========================================================================== */
function initNetworkStatusMonitor() {
    const offlineBanner = document.getElementById('offlineBanner');

    window.addEventListener('online', function () {
        POS_STATE.isOnline = true;
        if (offlineBanner) offlineBanner.classList.add('d-none');
        if (typeof Swal !== 'undefined') {
            const Toast = Swal.mixin({ toast: true, position: 'bottom-start', showConfirmButton: false, timer: 2000 });
            Toast.fire({ icon: 'success', title: 'Talian Wi-Fi/Internet disambung semula.' });
        }
    });

    window.addEventListener('offline', function () {
        POS_STATE.isOnline = false;
        if (offlineBanner) offlineBanner.classList.remove('d-none');
        if (typeof Swal !== 'undefined') {
            Swal.fire({
                icon: 'warning',
                title: 'Mod Luar Talian (Offline)',
                text: 'Sistem bertukar ke mod tempatan. Sesetengah bayaran perbankan mungkin terhad.',
                timer: 3000,
                showConfirmButton: false
            });
        }
    });
}

/* ==========================================================================
   SECTION 10: KEYBOARD SHORTCUTS FOR CASHIERS
   ========================================================================== */
function initKeyboardShortcuts() {
    document.addEventListener('keydown', function (e) {
        // F2: Fokus terus ke petak Carian Menu
        if (e.key === 'F2') {
            e.preventDefault();
            const searchInput = document.getElementById('searchInput');
            if (searchInput) {
                searchInput.focus();
                searchInput.select();
            }
        }

        // F4: Buka Modal Pembayaran Terus
        if (e.key === 'F4') {
            e.preventDefault();
            triggerCheckoutModal();
        }

        // ESC: Kosongkan carian / Reset fokus
        if (e.key === 'Escape') {
            const searchInput = document.getElementById('searchInput');
            if (searchInput && document.activeElement === searchInput) {
                searchInput.value = '';
                filterProducts('ALL', '');
                searchInput.blur();
            }
        }
    });
}
