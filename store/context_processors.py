from .models import Cart, Category

def cart_count(request):
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user, is_active=True).first()
        if cart:
            return {'cart_count': cart.total_items, 'cart_total': cart.total_price}
    return {'cart_count': 0, 'cart_total': 0}

def categories_processor(request):
    categories = Category.objects.filter(parent__isnull=True)
    return {'all_categories': categories}