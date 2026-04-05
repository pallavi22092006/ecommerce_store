// ============================================
// LOADING SPINNER FUNCTIONS
// ============================================

// Show loading spinner
function showLoading() {
    let spinner = document.querySelector('.spinner-wrapper');
    if (!spinner) {
        spinner = document.createElement('div');
        spinner.className = 'spinner-wrapper';
        spinner.innerHTML = '<div class="spinner-border text-light" role="status"><span class="visually-hidden">Loading...</span></div>';
        document.body.appendChild(spinner);
    }
    spinner.style.display = 'flex';
}

function hideLoading() {
    const spinner = document.querySelector('.spinner-wrapper');
    if (spinner) {
        spinner.style.display = 'none';
    }
}

// ============================================
// NOTIFICATION FUNCTIONS
// ============================================

// Show notification message
function showNotification(message, type) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3`;
    alertDiv.style.zIndex = '9999';
    alertDiv.style.minWidth = '300px';
    alertDiv.style.zIndex = '9999';
    alertDiv.innerHTML = `
        <i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alertDiv);
    
    setTimeout(() => {
        alertDiv.style.opacity = '0';
        setTimeout(() => {
            alertDiv.remove();
        }, 300);
    }, 3000);
}

// ============================================
// CSRF TOKEN FUNCTIONS
// ============================================

// Get CSRF token from cookies
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// ============================================
// AUTO-HIDE ALERTS
// ============================================

// Auto-hide alerts after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => {
                alert.remove();
            }, 300);
        }, 5000);
    });
});

// ============================================
// PRODUCT IMAGE GALLERY
// ============================================

// Change main product image when thumbnail is clicked
function changeMainImage(element) {
    const mainImage = document.getElementById('main-product-image');
    if (mainImage) {
        mainImage.src = element.src;
    }
}

// ============================================
// ADD TO CART FUNCTIONALITY
// ============================================

// Add to cart with AJAX
document.addEventListener('DOMContentLoaded', function() {
    const addToCartButtons = document.querySelectorAll('.add-to-cart-btn');
    
    addToCartButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const productId = this.getAttribute('data-product-id');
            const url = this.getAttribute('href');
            
            // Show loading state
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...';
            this.disabled = true;
            
            // Make AJAX request
            fetch(url, {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    // Update cart count in navbar
                    const cartCount = document.querySelector('.badge.bg-danger');
                    if (cartCount) {
                        cartCount.textContent = data.cart_total;
                        if (data.cart_total === 0) {
                            cartCount.style.display = 'none';
                        } else {
                            cartCount.style.display = 'inline-block';
                        }
                    }
                } else {
                    showNotification(data.message || 'Error adding to cart', 'danger');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showNotification('Error adding to cart. Please try again.', 'danger');
            })
            .finally(() => {
                // Reset button
                this.innerHTML = originalText;
                this.disabled = false;
            });
        });
    });
});

// ============================================
// WISHLIST FUNCTIONALITY
// ============================================

// Wishlist AJAX functionality
document.addEventListener('DOMContentLoaded', function() {
    const wishlistButtons = document.querySelectorAll('.wishlist-btn');
    
    wishlistButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const productId = this.getAttribute('data-product-id');
            const action = this.getAttribute('data-action');
            const nextUrl = this.getAttribute('data-next') || window.location.pathname;
            let url = this.href;
            
            // Add next parameter to URL
            if (!url.includes('next=')) {
                url += (url.includes('?') ? '&' : '?') + 'next=' + encodeURIComponent(nextUrl);
            }
            
            // Show loading state
            const originalIcon = this.innerHTML;
            this.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
            this.disabled = true;
            
            fetch(url, {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    
                    // Toggle button appearance
                    if (action === 'add') {
                        this.classList.remove('btn-outline-danger');
                        this.classList.add('btn-danger');
                        this.setAttribute('data-action', 'remove');
                        // Update href for remove action
                        const newUrl = `/wishlist/remove/${productId}/`;
                        this.href = newUrl + (newUrl.includes('?') ? '&' : '?') + 'next=' + encodeURIComponent(nextUrl);
                    } else {
                        this.classList.remove('btn-danger');
                        this.classList.add('btn-outline-danger');
                        this.setAttribute('data-action', 'add');
                        // Update href for add action
                        const newUrl = `/wishlist/add/${productId}/`;
                        this.href = newUrl + (newUrl.includes('?') ? '&' : '?') + 'next=' + encodeURIComponent(nextUrl);
                    }
                } else {
                    showNotification(data.message || 'Error updating wishlist', 'danger');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showNotification('Error updating wishlist', 'danger');
            })
            .finally(() => {
                this.innerHTML = originalIcon;
                this.disabled = false;
            });
        });
    });
});

// ============================================
// CART QUANTITY MANAGEMENT
// ============================================

// Quantity increment/decrement
function updateQuantity(input, change) {
    let newValue = parseInt(input.value) + change;
    if (newValue >= 1 && newValue <= parseInt(input.max)) {
        input.value = newValue;
        input.form.submit();
    }
}

// Cart item quantity update on change
document.querySelectorAll('.cart-quantity-input').forEach(input => {
    input.addEventListener('change', function() {
        if (this.value < 1) this.value = 1;
        if (this.value > this.max) this.value = this.max;
        this.form.submit();
    });
});

// Confirm before removing item
document.querySelectorAll('.delete-item').forEach(button => {
    button.addEventListener('click', function(e) {
        if (!confirm('Are you sure you want to remove this item?')) {
            e.preventDefault();
        }
    });
});

// ============================================
// SEARCH FUNCTIONALITY
// ============================================

// Search suggestions
let searchTimeout;
const searchInput = document.querySelector('input[name="search"]');
if (searchInput) {
    searchInput.addEventListener('input', function() {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            if (this.value.length > 2) {
                // Implement search suggestions
                console.log('Searching for:', this.value);
            }
        }, 500);
    });
}

// ============================================
// PRICE FILTER FUNCTIONALITY
// ============================================

// Fix for price filter inputs - prevent None values
document.addEventListener('DOMContentLoaded', function() {
    const priceFilterForm = document.getElementById('priceFilterForm');
    if (priceFilterForm) {
        priceFilterForm.addEventListener('submit', function(e) {
            const minPrice = document.querySelector('input[name="min_price"]');
            const maxPrice = document.querySelector('input[name="max_price"]');
            
            // Clear empty or invalid values
            if (minPrice && (minPrice.value === 'None' || minPrice.value === '')) {
                minPrice.value = '';
                minPrice.disabled = true;
            }
            
            if (maxPrice && (maxPrice.value === 'None' || maxPrice.value === '')) {
                maxPrice.value = '';
                maxPrice.disabled = true;
            }
        });
    }
});

// Price range slider (requires noUiSlider library)
function initializePriceSlider() {
    const slider = document.getElementById('price-slider');
    if (slider && typeof noUiSlider !== 'undefined') {
        noUiSlider.create(slider, {
            start: [0, 1000],
            connect: true,
            range: {
                'min': 0,
                'max': 1000
            }
        });
        
        slider.noUiSlider.on('update', function(values) {
            document.getElementById('price-min').value = Math.round(values[0]);
            document.getElementById('price-max').value = Math.round(values[1]);
        });
    }
}

// ============================================
// SCROLL FUNCTIONALITY
// ============================================

// Smooth scroll to top
function scrollToTop() {
    window.scrollTo({
        top: 0,
        behavior: 'smooth'
    });
}

// Back to top button
window.addEventListener('scroll', function() {
    const backToTop = document.getElementById('back-to-top');
    if (backToTop) {
        if (window.pageYOffset > 300) {
            backToTop.style.display = 'block';
        } else {
            backToTop.style.display = 'none';
        }
    }
});

// ============================================
// TOOLTIP INITIALIZATION
// ============================================

// Initialize Bootstrap tooltips
var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl)
});

// ============================================
// PRODUCT RATING STARS
// ============================================

// Set rating stars
function setRating(rating) {
    const stars = document.querySelectorAll('.rating-star');
    stars.forEach((star, index) => {
        if (index < rating) {
            star.classList.add('text-warning');
        } else {
            star.classList.remove('text-warning');
        }
    });
    const ratingValue = document.getElementById('rating-value');
    if (ratingValue) {
        ratingValue.value = rating;
    }
}

// ============================================
// CHECKOUT FORM VALIDATION
// ============================================

// Checkout form validation
const checkoutForm = document.getElementById('checkout-form');
if (checkoutForm) {
    checkoutForm.addEventListener('submit', function(e) {
        const shippingAddress = document.getElementById('id_shipping_address');
        const phone = document.getElementById('id_phone');
        const email = document.getElementById('id_email');
        
        if (shippingAddress && !shippingAddress.value.trim()) {
            e.preventDefault();
            showNotification('Please enter shipping address', 'danger');
            return false;
        }
        
        if (phone && !phone.value.trim()) {
            e.preventDefault();
            showNotification('Please enter phone number', 'danger');
            return false;
        }
        
        if (email && !email.value.trim()) {
            e.preventDefault();
            showNotification('Please enter email address', 'danger');
            return false;
        }
        
        if (email && email.value.trim() && !isValidEmail(email.value.trim())) {
            e.preventDefault();
            showNotification('Please enter a valid email address', 'danger');
            return false;
        }
        
        showLoading();
    });
}

// Email validation helper function
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

// ============================================
// QUANTITY CONTROL BUTTONS
// ============================================

// Create quantity control buttons dynamically
function createQuantityControls(containerId, productId, currentQuantity, maxQuantity) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    container.innerHTML = `
        <div class="input-group" style="width: 130px;">
            <button class="btn btn-outline-secondary" type="button" onclick="decrementQuantity(${productId})">
                <i class="fas fa-minus"></i>
            </button>
            <input type="number" id="quantity-${productId}" value="${currentQuantity}" min="1" max="${maxQuantity}" class="form-control text-center" onchange="updateQuantityValue(${productId})">
            <button class="btn btn-outline-secondary" type="button" onclick="incrementQuantity(${productId}, ${maxQuantity})">
                <i class="fas fa-plus"></i>
            </button>
        </div>
    `;
}

function incrementQuantity(productId, maxQuantity) {
    const input = document.getElementById(`quantity-${productId}`);
    let newValue = parseInt(input.value) + 1;
    if (newValue <= maxQuantity) {
        input.value = newValue;
        updateCartItem(productId, newValue);
    }
}

function decrementQuantity(productId) {
    const input = document.getElementById(`quantity-${productId}`);
    let newValue = parseInt(input.value) - 1;
    if (newValue >= 1) {
        input.value = newValue;
        updateCartItem(productId, newValue);
    }
}

function updateQuantityValue(productId) {
    const input = document.getElementById(`quantity-${productId}`);
    let newValue = parseInt(input.value);
    const maxQuantity = parseInt(input.max);
    
    if (isNaN(newValue) || newValue < 1) {
        newValue = 1;
    }
    if (newValue > maxQuantity) {
        newValue = maxQuantity;
    }
    
    input.value = newValue;
    updateCartItem(productId, newValue);
}

function updateCartItem(productId, quantity) {
    // This function should be implemented to update cart via AJAX
    console.log(`Update product ${productId} to quantity ${quantity}`);
    // You can implement AJAX call here to update cart
}

// ============================================
// PAGE LOAD INITIALIZATION
// ============================================

// Initialize all components when page loads
document.addEventListener('DOMContentLoaded', function() {
    // Initialize price slider if exists
    initializePriceSlider();
    
    // Add active class to current nav item
    const currentPath = window.location.pathname;
    document.querySelectorAll('.nav-link').forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
    
    console.log('E-Store JavaScript initialized successfully');
});