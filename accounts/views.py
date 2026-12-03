"""
Views for customer authentication, account dashboard, order tracking, and addresses.
"""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.models import Order
from .forms import AddressForm, RegisterForm, UserProfileForm
from .models import Address


def register_view(request):
    """Register a new customer account and sign them in."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to UrbanThread, {user.first_name or user.username}!')
            return redirect('accounts:dashboard')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def dashboard_view(request):
    """Render customer dashboard with profile update and order history."""
    profile = request.user.profile
    if request.method == 'POST':
        profile_form = UserProfileForm(request.POST, instance=profile)
        if profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:dashboard')
    else:
        profile_form = UserProfileForm(instance=profile)

    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    return render(
        request,
        'accounts/dashboard.html',
        {
            'profile_form': profile_form,
            'orders': orders,
        },
    )


@login_required
def order_detail_view(request, order_number):
    """Display full order details and fulfillment status tracker."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'accounts/order_detail.html', {'order': order})


@login_required
def address_list_view(request):
    """List saved addresses and handle adding a new address."""
    addresses = request.user.addresses.all()
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            address.save()
            messages.success(request, 'Address saved.')
            return redirect('accounts:address_list')
    else:
        form = AddressForm()

    return render(
        request,
        'accounts/address_list.html',
        {
            'addresses': addresses,
            'form': form,
        },
    )


@login_required
@require_POST
def address_delete_view(request, address_id):
    """Delete a saved shipping address belonging to the current user."""
    address = get_object_or_404(Address, id=address_id, user=request.user)
    address.delete()
    messages.info(request, 'Address deleted.')
    return redirect('accounts:address_list')


@login_required
@require_POST
def address_set_default_view(request, address_id):
    """Mark a saved address as the default shipping address."""
    address = get_object_or_404(Address, id=address_id, user=request.user)
    address.is_default = True
    address.save()
    messages.success(request, 'Default address updated.')
    return redirect('accounts:address_list')
