"""
Automated integration tests covering UrbanThread storefront, cart, checkout,
verified-purchaser reviews, and superuser-only admin analytics.
"""

from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from orders.models import Order
from store.models import Category, Product, ProductVariant, Review, WishlistItem


class UrbanThreadFlowTests(TestCase):
    """End-to-end tests for customer and admin workflows."""

    def setUp(self):
        self.category = Category.objects.create(name='Hoodies', is_active=True)
        self.product = Product.objects.create(
            category=self.category,
            name='Apex 450GSM Hoodie',
            price=Decimal('115.00'),
            description='Heavyweight French terry hoodie.',
            is_bestseller=True,
            is_new_arrival=True,
            is_active=True,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            size='L',
            color='Charcoal',
            color_hex='#222222',
            sku='UT-TEST-001',
            stock_quantity=10,
        )
        self.customer = User.objects.create_user(
            username='buyer',
            email='buyer@example.com',
            password='BuyerPass123!',
        )
        self.superuser = User.objects.create_superuser(
            username='superadmin',
            email='admin@example.com',
            password='AdminPass123!',
        )

    def test_storefront_pages_render(self):
        """Homepage, PLP, PDP, and static pages return HTTP 200."""
        for url in [
            reverse('store:home'),
            reverse('store:product_list'),
            self.product.get_absolute_url(),
            reverse('store:about'),
            reverse('store:contact'),
            reverse('store:faqs'),
            reverse('store:return_policy'),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)

    def test_plp_filtering_and_search(self):
        """PLP filters by category, size, color, and search query."""
        resp = self.client.get(
            reverse('store:product_list'),
            {'category': 'hoodies', 'size': 'L', 'color': 'Charcoal', 'q': 'Apex'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Apex 450GSM Hoodie')

    def test_cart_and_guest_checkout_decrements_stock(self):
        """Adding to cart, updating qty, and completing simulated payment deducts stock."""
        # Add 1 to cart
        resp = self.client.post(
            reverse('cart:add'),
            {'variant_id': self.variant.id, 'quantity': 1, 'action': 'add'},
        )
        self.assertRedirects(resp, reverse('cart:detail'))

        # Update quantity to 2
        resp = self.client.post(
            reverse('cart:update', kwargs={'variant_id': self.variant.id}),
            {'quantity': 2},
        )
        self.assertRedirects(resp, reverse('cart:detail'))

        # Guest checkout
        resp = self.client.post(
            reverse('orders:checkout'),
            {
                'full_name': 'Jane Doe',
                'email': 'jane@example.com',
                'phone': '555-0199',
                'address_line_1': '123 Main St',
                'address_line_2': '',
                'city': 'New York',
                'state': 'NY',
                'postal_code': '10001',
                'country': 'United States',
            },
        )
        order = Order.objects.get(email='jane@example.com')
        self.assertRedirects(
            resp, reverse('orders:payment', kwargs={'order_number': order.order_number})
        )

        # Complete simulated Stripe test payment
        resp = self.client.post(
            reverse('orders:payment', kwargs={'order_number': order.order_number})
        )
        self.assertRedirects(
            resp, reverse('orders:success', kwargs={'order_number': order.order_number})
        )

        order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PAYMENT_PAID)
        self.assertEqual(self.variant.stock_quantity, 8)

    def test_verified_purchaser_only_reviews(self):
        """Only users with a paid order for the product can submit a review."""
        self.client.force_login(self.customer)
        review_url = reverse('store:submit_review', kwargs={'slug': self.product.slug})

        # Before purchasing -> rejected
        self.client.post(
            review_url,
            {'rating': 5, 'title': 'Great', 'comment': 'Love it'},
        )
        self.assertEqual(Review.objects.count(), 0)

        # Complete an order as logged-in customer
        self.client.post(
            reverse('cart:add'),
            {'variant_id': self.variant.id, 'quantity': 1, 'action': 'buy_now'},
        )
        self.client.post(
            reverse('orders:checkout'),
            {
                'full_name': 'Buyer User',
                'email': 'buyer@example.com',
                'phone': '555-0100',
                'address_line_1': '100 Broadway',
                'city': 'New York',
                'state': 'NY',
                'postal_code': '10001',
                'country': 'United States',
            },
        )
        order = Order.objects.get(user=self.customer)
        self.client.get(
            reverse('orders:success', kwargs={'order_number': order.order_number})
        )

        # After purchasing -> allowed
        self.client.post(
            review_url,
            {'rating': 5, 'title': 'Verified Great', 'comment': 'Solid heavyweight fit.'},
        )
        self.assertEqual(Review.objects.count(), 1)

    def test_wishlist_toggle(self):
        """Logged-in user can add and remove a product from wishlist."""
        self.client.force_login(self.customer)
        url = reverse('store:toggle_wishlist', kwargs={'product_id': self.product.id})
        self.client.post(url)
        self.assertEqual(WishlistItem.objects.count(), 1)
        self.client.post(url)
        self.assertEqual(WishlistItem.objects.count(), 0)

    def test_admin_restricted_to_superusers(self):
        """Non-superusers cannot access /admin/, superusers see analytics dashboard."""
        self.client.force_login(self.customer)
        resp = self.client.get('/admin/')
        self.assertEqual(resp.status_code, 302)

        self.client.force_login(self.superuser)
        resp = self.client.get('/admin/')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'UrbanThread Store Analytics')
