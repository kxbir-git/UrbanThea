"""
Session-based shopping cart manager for UrbanThread.
"""

from decimal import Decimal
from django.conf import settings

from store.models import ProductVariant


class Cart:
    """Manage shopping cart items stored in the user's Django session."""

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart

    def add(self, variant, quantity=1, override_quantity=False):
        """Add a ProductVariant to the cart or update its quantity."""
        variant_id = str(variant.id)
        if variant_id not in self.cart:
            self.cart[variant_id] = {
                'quantity': 0,
                'price': str(variant.product.price),
            }
        if override_quantity:
            new_qty = quantity
        else:
            new_qty = self.cart[variant_id]['quantity'] + quantity

        # Clamp to available stock
        new_qty = max(1, min(new_qty, variant.stock_quantity))
        self.cart[variant_id]['quantity'] = new_qty
        self.save()

    def remove(self, variant_id):
        """Remove a variant from the cart."""
        vid = str(variant_id)
        if vid in self.cart:
            del self.cart[vid]
            self.save()

    def clear(self):
        """Empty the cart from the session."""
        if settings.CART_SESSION_ID in self.session:
            del self.session[settings.CART_SESSION_ID]
            self.save()

    def save(self):
        """Mark the session as modified so Django persists changes."""
        self.session.modified = True

    def __iter__(self):
        """Iterate over cart items, enriching with ProductVariant objects."""
        variant_ids = [int(vid) for vid in self.cart.keys()]
        variants = ProductVariant.objects.select_related('product').filter(
            id__in=variant_ids
        )
        variant_map = {str(v.id): v for v in variants}

        for vid, item_data in list(self.cart.items()):
            variant = variant_map.get(vid)
            if not variant:
                continue
            price = variant.product.price
            quantity = item_data['quantity']
            yield {
                'variant': variant,
                'product': variant.product,
                'price': price,
                'quantity': quantity,
                'line_total': price * quantity,
            }

    def __len__(self):
        """Return total number of units in the cart."""
        return sum(item['quantity'] for item in self.cart.values())

    def get_subtotal(self):
        """Return subtotal Decimal across all valid items in the cart."""
        return sum(
            item['line_total'] for item in self
        ) or Decimal('0.00')

    def get_shipping_cost(self):
        """Return shipping cost (free over FREE_SHIPPING_THRESHOLD)."""
        subtotal = self.get_subtotal()
        if subtotal == Decimal('0.00'):
            return Decimal('0.00')
        threshold = Decimal(str(settings.FREE_SHIPPING_THRESHOLD))
        if subtotal >= threshold:
            return Decimal('0.00')
        return Decimal(str(settings.STANDARD_SHIPPING_COST))

    def get_total_price(self):
        """Return total order amount including shipping."""
        return self.get_subtotal() + self.get_shipping_cost()
