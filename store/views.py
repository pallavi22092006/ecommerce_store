from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from .models import Product, Cart, CartItem, Order, OrderItem, Category, Wishlist, ProductReview
from .forms import UserRegistrationForm, UserLoginForm, CheckoutForm, ProfileUpdateForm, ProductReviewForm
import json

def register(request):
    if request.user.is_authenticated:
        return redirect('product_list')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome {user.username}! Your account has been created successfully.')
            return redirect('product_list')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = UserRegistrationForm()
    
    return render(request, 'store/register.html', {'form': form})

def user_login(request):
    if request.user.is_authenticated:
        return redirect('product_list')
    
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            
            # Redirect to next page if exists
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('product_list')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm()
    
    return render(request, 'store/login.html', {'form': form})

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('product_list')

def product_list(request):
    products = Product.objects.filter(is_active=True, stock__gt=0)
    categories = Category.objects.filter(parent__isnull=True)
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    
    # Filter by category
    category_id = request.GET.get('category')
    if category_id and category_id.isdigit():
        products = products.filter(category_id=category_id)
    else:
        category_id = None
    
    # Handle price range properly
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    
    # Process min_price
    if min_price and min_price != 'None' and min_price.strip():
        try:
            min_price_val = float(min_price)
            if min_price_val >= 0:
                products = products.filter(price__gte=min_price_val)
            else:
                min_price = None
        except (ValueError, TypeError):
            min_price = None
    else:
        min_price = None
    
    # Process max_price
    if max_price and max_price != 'None' and max_price.strip():
        try:
            max_price_val = float(max_price)
            if max_price_val >= 0:
                products = products.filter(price__lte=max_price_val)
            else:
                max_price = None
        except (ValueError, TypeError):
            max_price = None
    else:
        max_price = None
    
    # Sorting
    sort_by = request.GET.get('sort', 'newest')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'name_asc':
        products = products.order_by('name')
    elif sort_by == 'name_desc':
        products = products.order_by('-name')
    else:
        products = products.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    products_page = paginator.get_page(page_number)
    
    # Featured products
    featured_products = Product.objects.filter(is_featured=True, is_active=True)[:4]
    
    context = {
        'products': products_page,
        'categories': categories,
        'search_query': search_query,
        'current_category': category_id,
        'sort_by': sort_by,
        'featured_products': featured_products,
        'min_price': min_price if min_price else '',
        'max_price': max_price if max_price else '',
    }
    return render(request, 'store/product_list.html', context)

def product_detail(request, product_id, slug=None):
    try:
        product = get_object_or_404(Product, id=product_id, is_active=True)
    except:
        messages.error(request, "Product not found.")
        return redirect('product_list')
    
    # Get related products (same category)
    related_products = Product.objects.filter(
        category=product.category, 
        is_active=True
    ).exclude(id=product.id)[:4]
    
    # Get product reviews
    reviews = product.reviews.filter(is_approved=True)
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
    
    # Check if product is in wishlist
    in_wishlist = False
    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(user=request.user, product=product).exists()
    
    # Handle review form
    review_form = ProductReviewForm()
    if request.method == 'POST' and request.user.is_authenticated:
        review_form = ProductReviewForm(request.POST)
        if review_form.is_valid():
            review = review_form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()
            messages.success(request, 'Your review has been submitted!')
            return redirect('product_detail', product_id=product.id, slug=product.slug)
    
    context = {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'review_form': review_form,
        'in_wishlist': in_wishlist,
    }
    return render(request, 'store/product_detail.html', context)

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    # Check if product is in stock
    if product.stock <= 0:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': f'Sorry, {product.name} is out of stock.'
            })
        messages.error(request, f'Sorry, {product.name} is out of stock.')
        return redirect('product_detail', product_id=product.id, slug=product.slug)
    
    # Handle cart for authenticated users
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(
            user=request.user,
            is_active=True,
            defaults={'user': request.user}
        )
    else:
        # For guest users - create cart with session
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        cart, created = Cart.objects.get_or_create(
            session_key=session_key,
            is_active=True,
            defaults={'session_key': session_key}
        )
    
    # Get or create cart item
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )
    
    if not created:
        # Check if adding more exceeds stock
        if cart_item.quantity + 1 <= product.stock:
            cart_item.quantity += 1
            cart_item.save()
            message = f'Added another {product.name} to your cart.'
        else:
            message = f'Sorry, only {product.stock} items available in stock.'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': message
                })
            messages.error(request, message)
            return redirect('cart_view')
    else:
        message = f'{product.name} has been added to your cart.'
    
    # AJAX request handling
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'cart_total': cart.total_items,
            'message': message
        })
    
    messages.success(request, message)
    return redirect('cart_view')

@login_required
def update_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user, cart__is_active=True)
    
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > 0 and quantity <= cart_item.product.stock:
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, 'Cart updated successfully.')
        elif quantity == 0:
            cart_item.delete()
            messages.success(request, 'Item removed from cart.')
        else:
            messages.error(request, f'Invalid quantity. Maximum available: {cart_item.product.stock}')
    
    return redirect('cart_view')

@login_required
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user, cart__is_active=True)
    product_name = cart_item.product.name
    cart_item.delete()
    messages.success(request, f'{product_name} has been removed from your cart.')
    return redirect('cart_view')

@login_required
def cart_view(request):
    cart = Cart.objects.filter(user=request.user, is_active=True).first()
    
    if not cart:
        cart = Cart.objects.create(user=request.user, is_active=True)
    
    # Get recommended products
    recommended_products = Product.objects.filter(is_active=True).exclude(
        id__in=cart.items.values_list('product_id', flat=True)
    )[:4]
    
    context = {
        'cart': cart,
        'recommended_products': recommended_products,
    }
    return render(request, 'store/cart.html', context)

@login_required
def checkout(request):
    cart = Cart.objects.filter(user=request.user, is_active=True).first()
    
    if not cart or cart.items.count() == 0:
        messages.error(request, 'Your cart is empty. Please add some items before checkout.')
        return redirect('cart_view')
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST, user=request.user)
        if form.is_valid():
            with transaction.atomic():
                # Create order
                order = Order.objects.create(
                    user=request.user,
                    total_amount=cart.subtotal,
                    tax_amount=cart.tax,
                    shipping_charge=50,
                    discount_amount=0,
                    shipping_address=form.cleaned_data['shipping_address'],
                    billing_address=form.cleaned_data.get('billing_address') or form.cleaned_data['shipping_address'],
                    phone=form.cleaned_data['phone'],
                    email=form.cleaned_data['email'],
                    payment_method=form.cleaned_data['payment_method'],
                    notes=form.cleaned_data.get('notes', ''),
                )
                
                # Create order items and update stock
                for cart_item in cart.items.filter(is_active=True):
                    OrderItem.objects.create(
                        order=order,
                        product=cart_item.product,
                        product_name=cart_item.product.name,
                        product_price=cart_item.product.price,
                        quantity=cart_item.quantity
                    )
                    
                    # Update product stock
                    cart_item.product.stock -= cart_item.quantity
                    cart_item.product.save()
                
                # Deactivate current cart
                cart.is_active = False
                cart.save()
                
                messages.success(request, f'Order placed successfully! Your order number is {order.order_number}.')
                
                # Redirect based on payment method
                if order.payment_method == 'cod':
                    return redirect('order_success', order_id=order.id)
                else:
                    return redirect('order_success', order_id=order.id)
        else:
            for error in form.errors.values():
                messages.error(request, error)
    else:
        form = CheckoutForm(user=request.user)
    
    context = {
        'cart': cart,
        'form': form,
    }
    return render(request, 'store/checkout.html', context)

@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'store/order_success.html', {'order': order})

@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    orders_page = paginator.get_page(page_number)
    
    return render(request, 'store/my_orders.html', {'orders': orders_page})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})

@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if order.status in ['pending', 'processing']:
        # Restore stock
        for item in order.items.all():
            product = item.product
            product.stock += item.quantity
            product.save()
        
        order.status = 'cancelled'
        order.save()
        messages.success(request, f'Order {order.order_number} has been cancelled.')
    else:
        messages.error(request, 'This order cannot be cancelled.')
    
    return redirect('my_orders')

@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('profile')
    else:
        form = ProfileUpdateForm(instance=request.user)
    
    # Get user's orders
    recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    
    return render(request, 'store/profile.html', {
        'form': form,
        'recent_orders': recent_orders
    })

@login_required
def wishlist_view(request):
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related('product')
    
    context = {
        'wishlist_items': wishlist_items,
    }
    return render(request, 'store/wishlist.html', context)

@login_required
def add_to_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    
    # Handle AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'{product.name} added to your wishlist.',
            'action': 'add',
            'in_wishlist': True
        })
    
    if created:
        messages.success(request, f'{product.name} added to your wishlist.')
    else:
        messages.info(request, f'{product.name} is already in your wishlist.')
    
    # Redirect back to the same page
    next_url = request.GET.get('next', 'wishlist_view')
    return redirect(next_url)

@login_required
def remove_from_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    deleted, _ = Wishlist.objects.filter(user=request.user, product=product).delete()
    
    # Handle AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'{product.name} removed from your wishlist.',
            'action': 'remove',
            'in_wishlist': False
        })
    
    messages.success(request, f'{product.name} removed from your wishlist.')
    next_url = request.GET.get('next', 'wishlist_view')
    return redirect(next_url)

def about(request):
    return render(request, 'store/about.html')

def contact(request):
    if request.method == 'POST':
        # Handle contact form submission
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        # Here you would typically send an email or save to database
        messages.success(request, 'Thank you for your message! We will get back to you soon.')
        return redirect('contact')
    
    return render(request, 'store/contact.html')