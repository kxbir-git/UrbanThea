"""
Template context processor exposing active categories and wishlist count globally.
"""

from .models import Category, WishlistItem


def store_context(request):
    """Provide active categories for navbar dropdowns and wishlist count."""
    categories = Category.objects.filter(is_active=True).order_by('name')
    wishlist_count = 0
    if request.user.is_authenticated:
        wishlist_count = WishlistItem.objects.filter(user=request.user).count()
    return {
        'nav_categories': categories,
        'wishlist_count': wishlist_count,
    }
