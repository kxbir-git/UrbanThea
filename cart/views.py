"""
Views for managing the session-based shopping cart.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from store.models import ProductVariant
from .cart import Cart


def cart_detail_view(request):
    """Display the shopping cart with item quantities and totals."""
    cart = Cart(request)
    return render(request, 'cart/cart_detail.html', {'cart': cart})


@require_POST
def cart_add_view(request):
    """Add a product variant to the cart; supports 'Add to Cart' and 'Buy Now'."""
    cart = Cart(request)
    variant_id = request.POST.get('variant_id')
    quantity = int(request.POST.get('quantity', 1) or 1)
    action = request.POST.get('action', 'add')

    variant = get_object_or_404(
        ProductVariant.objects.select_related('product'),
        id=variant_id,
        product__is_active=True,
    )

    if variant.stock_quantity < 1:
        messages.error(request, 'Sorry, this variant is currently out of stock.')
        return redirect('store:product_detail', slug=variant.product.slug)

    cart.add(variant=variant, quantity=max(1, quantity))

    if action == 'buy_now':
        return redirect('orders:checkout')

    messages.success(
        request,
        f'Added {variant.product.name} ({variant.size} / {variant.color}) to your cart.',
    )
    return redirect('cart:detail')


@require_POST
def cart_update_view(request, variant_id):
    """Update the quantity of a variant in the shopping cart."""
    cart = Cart(request)
    variant = get_object_or_404(ProductVariant, id=variant_id)
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity <= 0:
        cart.remove(variant_id)
        messages.info(request, f'Removed {variant.product.name} from your cart.')
    elif variant.stock_quantity < 1:
        cart.remove(variant_id)
        messages.warning(request, f'{variant.product.name} is now out of stock.')
    else:
        cart.add(variant=variant, quantity=quantity, override_quantity=True)
        messages.success(request, 'Cart updated.')

    return redirect('cart:detail')


@require_POST
def cart_remove_view(request, variant_id):
    """Remove a variant from the shopping cart."""
    cart = Cart(request)
    cart.remove(variant_id)
    messages.info(request, 'Item removed from your cart.')
    return redirect('cart:detail')
