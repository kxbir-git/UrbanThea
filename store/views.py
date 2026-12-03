"""
Views for the UrbanThread storefront: homepage, PLP, PDP, search, reviews, wishlist, and static pages.
"""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.models import Order, OrderItem
from .forms import ContactForm, ReviewForm
from .models import Category, Product, ProductVariant, Review, WishlistItem


def user_is_verified_purchaser(user, product):
    """Return True if the authenticated user has a paid, non-cancelled order for this product."""
    if not user.is_authenticated:
        return False
    return OrderItem.objects.filter(
        order__user=user,
        order__payment_status=Order.PAYMENT_PAID,
        product=product,
    ).exclude(order__status=Order.STATUS_CANCELLED).exists()


def home_view(request):
    """Render homepage with hero banner, bestsellers carousel, and new arrivals."""
    bestsellers = (
        Product.objects.filter(is_active=True, is_bestseller=True)
        .prefetch_related('images', 'variants')[:8]
    )
    new_arrivals = (
        Product.objects.filter(is_active=True, is_new_arrival=True)
        .prefetch_related('images', 'variants')[:8]
    )
    categories = Category.objects.filter(is_active=True)[:6]
    return render(
        request,
        'store/home.html',
        {
            'bestsellers': bestsellers,
            'new_arrivals': new_arrivals,
            'categories': categories,
        },
    )


def product_list_view(request):
    """Render Product Listing Page (PLP) with category, size, color, and search filters."""
    products = (
        Product.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('images', 'variants')
    )

    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    size_filter = request.GET.get('size', '').strip()
    color_filter = request.GET.get('color', '').strip()
    sort_by = request.GET.get('sort', 'newest').strip()

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )
    if category_slug:
        products = products.filter(category__slug=category_slug)
    if size_filter:
        products = products.filter(
            variants__size=size_filter,
            variants__stock_quantity__gt=0,
        )
    if color_filter:
        products = products.filter(
            variants__color__iexact=color_filter,
            variants__stock_quantity__gt=0,
        )

    products = products.distinct()

    if sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = Category.objects.filter(is_active=True)
    available_sizes = [choice[0] for choice in ProductVariant.SIZE_CHOICES]
    available_colors = (
        ProductVariant.objects.values_list('color', flat=True)
        .distinct()
        .order_by('color')
    )

    return render(
        request,
        'store/product_list.html',
        {
            'page_obj': page_obj,
            'categories': categories,
            'available_sizes': available_sizes,
            'available_colors': available_colors,
            'selected_category': category_slug,
            'selected_size': size_filter,
            'selected_color': color_filter,
            'selected_sort': sort_by,
            'query': query,
        },
    )


def product_detail_view(request, slug):
    """Render Product Detail Page (PDP) with gallery, size chart, variants, and reviews."""
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related(
            'images', 'variants', 'reviews__user'
        ),
        slug=slug,
        is_active=True,
    )
    variants = product.variants.all()
    images = product.images.all()
    reviews = product.reviews.all()

    can_review = False
    has_reviewed = False
    in_wishlist = False
    if request.user.is_authenticated:
        has_reviewed = Review.objects.filter(
            product=product, user=request.user
        ).exists()
        can_review = (
            user_is_verified_purchaser(request.user, product) and not has_reviewed
        )
        in_wishlist = WishlistItem.objects.filter(
            user=request.user, product=product
        ).exists()

    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(id=product.id)
        .prefetch_related('images')[:4]
    )

    return render(
        request,
        'store/product_detail.html',
        {
            'product': product,
            'variants': variants,
            'images': images,
            'reviews': reviews,
            'can_review': can_review,
            'has_reviewed': has_reviewed,
            'in_wishlist': in_wishlist,
            'review_form': ReviewForm(),
            'related_products': related_products,
        },
    )


@login_required
@require_POST
def submit_review_view(request, slug):
    """Allow verified purchasers to submit a single review per product."""
    product = get_object_or_404(Product, slug=slug, is_active=True)

    if not user_is_verified_purchaser(request.user, product):
        messages.error(
            request,
            'Only verified purchasers of this item can leave a review.',
        )
        return redirect('store:product_detail', slug=slug)

    if Review.objects.filter(product=product, user=request.user).exists():
        messages.info(request, 'You have already reviewed this product.')
        return redirect('store:product_detail', slug=slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.is_verified_purchase = True
        review.save()
        messages.success(request, 'Thank you! Your verified review has been posted.')
    else:
        messages.error(request, 'Please correct the errors in your review.')

    return redirect('store:product_detail', slug=slug)


@login_required
def wishlist_view(request):
    """Display the logged-in user's wishlist."""
    items = (
        WishlistItem.objects.filter(user=request.user)
        .select_related('product', 'product__category')
        .prefetch_related('product__images')
    )
    return render(request, 'store/wishlist.html', {'wishlist_items': items})


@login_required
@require_POST
def toggle_wishlist_view(request, product_id):
    """Add or remove a product from the logged-in user's wishlist."""
    product = get_object_or_404(Product, id=product_id, is_active=True)
    item, created = WishlistItem.objects.get_or_create(
        user=request.user, product=product
    )
    if created:
        messages.success(request, f'Added "{product.name}" to your wishlist.')
    else:
        item.delete()
        messages.info(request, f'Removed "{product.name}" from your wishlist.')

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('store:product_detail', slug=product.slug)


def contact_view(request):
    """Render Contact Us page and dispatch support inquiry to console email."""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            send_mail(
                subject=f"[UrbanThread Contact] {cd['subject']}",
                message=f"From: {cd['name']} <{cd['email']}>\n\n{cd['message']}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.DEFAULT_FROM_EMAIL],
                fail_silently=True,
            )
            messages.success(
                request,
                'Your message has been sent! Our support team will reply shortly.',
            )
            return redirect('store:contact')
    else:
        form = ContactForm()

    return render(request, 'store/contact.html', {'form': form})
