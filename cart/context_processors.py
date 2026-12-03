"""
Template context processor exposing the active cart globally.
"""

from .cart import Cart


def cart_context(request):
    """Add cart instance and item count to all template contexts."""
    cart = Cart(request)
    return {
        'cart': cart,
        'cart_count': len(cart),
    }
