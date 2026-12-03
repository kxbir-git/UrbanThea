"""
Checkout, Stripe test-mode payment, and order confirmation views.
"""

from decimal import Decimal
import stripe
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.models import Address
from cart.cart import Cart
from store.models import ProductVariant
from .forms import CheckoutForm
from .models import Order, OrderItem


def _send_order_confirmation_email(order):
    """Dispatch order confirmation email via configured backend (console in dev)."""
    lines = [
        f'Thank you for your UrbanThread order ({order.order_number})!',
        '',
        'Order Summary:',
    ]
    for item in order.items.all():
        lines.append(
            f'- {item.quantity}x {item.product_name} ({item.size}/{item.color}) '
            f'@ ${item.unit_price} = ${item.line_total}'
        )
    lines.extend([
        '',
        f'Subtotal: ${order.subtotal}',
        f'Shipping: ${order.shipping_cost}',
        f'Total Paid: ${order.total_amount}',
        '',
        'Shipping To:',
        f'{order.full_name}',
        f'{order.address_line_1}',
        f'{order.city}, {order.state} {order.postal_code}',
        f'{order.country}',
    ])
    send_mail(
        subject=f'UrbanThread Order Confirmation - {order.order_number}',
        message='\n'.join(lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.email],
        fail_silently=True,
    )


def checkout_view(request):
    """Handle guest and logged-in checkout, creating a pending Order."""
    cart = Cart(request)
    if len(cart) == 0:
        messages.warning(request, 'Your shopping cart is empty.')
        return redirect('store:product_list')

    saved_addresses = []
    initial_data = {}
    if request.user.is_authenticated:
        saved_addresses = list(request.user.addresses.all())
        default_addr = next((a for a in saved_addresses if a.is_default), None)
        if not default_addr and saved_addresses:
            default_addr = saved_addresses[0]
        if default_addr:
            initial_data = {
                'full_name': default_addr.full_name,
                'email': request.user.email,
                'phone': default_addr.phone,
                'address_line_1': default_addr.address_line_1,
                'address_line_2': default_addr.address_line_2,
                'city': default_addr.city,
                'state': default_addr.state,
                'postal_code': default_addr.postal_code,
                'country': default_addr.country,
            }
        else:
            initial_data = {
                'full_name': request.user.get_full_name() or request.user.username,
                'email': request.user.email,
            }

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # Verify stock availability before creating the order
                cart_items = list(cart)
                for item in cart_items:
                    variant = ProductVariant.objects.select_for_update().get(
                        id=item['variant'].id
                    )
                    if variant.stock_quantity < item['quantity']:
                        messages.error(
                            request,
                            f'Insufficient stock for {variant.product.name} '
                            f'({variant.size}/{variant.color}).',
                        )
                        return redirect('cart:detail')

                order = form.save(commit=False)
                if request.user.is_authenticated:
                    order.user = request.user
                order.subtotal = cart.get_subtotal()
                order.shipping_cost = cart.get_shipping_cost()
                order.total_amount = cart.get_total_price()
                order.save()

                for item in cart_items:
                    variant = item['variant']
                    OrderItem.objects.create(
                        order=order,
                        product=variant.product,
                        variant=variant,
                        product_name=variant.product.name,
                        size=variant.size,
                        color=variant.color,
                        unit_price=variant.product.price,
                        quantity=item['quantity'],
                        line_total=item['line_total'],
                    )

                if request.user.is_authenticated and form.cleaned_data.get('save_address'):
                    Address.objects.get_or_create(
                        user=request.user,
                        full_name=order.full_name,
                        address_line_1=order.address_line_1,
                        postal_code=order.postal_code,
                        defaults={
                            'phone': order.phone,
                            'address_line_2': order.address_line_2,
                            'city': order.city,
                            'state': order.state,
                            'country': order.country,
                            'is_default': not request.user.addresses.exists(),
                        },
                    )

            return redirect('orders:payment', order_number=order.order_number)
    else:
        form = CheckoutForm(initial=initial_data)

    return render(
        request,
        'orders/checkout.html',
        {
            'form': form,
            'cart': cart,
            'saved_addresses': saved_addresses,
        },
    )


def payment_view(request, order_number):
    """Process Stripe Test Mode Checkout or simulated test payment gateway."""
    order = get_object_or_404(Order, order_number=order_number)

    if order.payment_status == Order.PAYMENT_PAID:
        return redirect('orders:success', order_number=order.order_number)

    # Use live Stripe Test Mode if STRIPE_SECRET_KEY is configured
    if settings.STRIPE_SECRET_KEY:
        stripe.api_key = settings.STRIPE_SECRET_KEY
        success_url = request.build_absolute_uri(
            reverse('orders:success', kwargs={'order_number': order.order_number})
        )
        cancel_url = request.build_absolute_uri(
            reverse('orders:cancel', kwargs={'order_number': order.order_number})
        )
        line_items = [
            {
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': f'{item.product_name} ({item.size}/{item.color})',
                    },
                    'unit_amount': int(item.unit_price * Decimal('100')),
                },
                'quantity': item.quantity,
            }
            for item in order.items.all()
        ]
        if order.shipping_cost > 0:
            line_items.append(
                {
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {'name': 'Standard Shipping'},
                        'unit_amount': int(order.shipping_cost * Decimal('100')),
                    },
                    'quantity': 1,
                }
            )
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            customer_email=order.email,
            success_url=success_url,
            cancel_url=cancel_url,
        )
        order.stripe_session_id = session.id
        order.save(update_fields=['stripe_session_id'])
        return redirect(session.url, code=303)

    # Built-in simulated Stripe Test Mode gateway when keys are not configured
    if request.method == 'POST':
        order.stripe_session_id = f'sim_test_{order.order_number}'
        order.save(update_fields=['stripe_session_id'])
        return redirect('orders:success', order_number=order.order_number)

    return render(
        request,
        'orders/payment_simulate.html',
        {'order': order},
    )


def order_success_view(request, order_number):
    """Finalize paid order, decrement stock atomically, clear cart, and send email."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__variant'),
        order_number=order_number,
    )

    if order.payment_status != Order.PAYMENT_PAID:
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if order.payment_status != Order.PAYMENT_PAID:
                for item in order.items.select_related('variant'):
                    if item.variant:
                        ProductVariant.objects.filter(pk=item.variant.pk).update(
                            stock_quantity=F('stock_quantity') - item.quantity
                        )
                order.payment_status = Order.PAYMENT_PAID
                order.save(update_fields=['payment_status', 'updated_at'])

                Cart(request).clear()
                _send_order_confirmation_email(order)

    return render(request, 'orders/order_success.html', {'order': order})


def order_cancel_view(request, order_number):
    """Handle cancelled or failed test payment."""
    order = get_object_or_404(Order, order_number=order_number)
    if order.payment_status == Order.PAYMENT_PENDING:
        order.payment_status = Order.PAYMENT_FAILED
        order.save(update_fields=['payment_status', 'updated_at'])
    return render(request, 'orders/order_cancel.html', {'order': order})
