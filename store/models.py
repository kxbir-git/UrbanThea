"""
Database models for the UrbanThread storefront catalog, variants, reviews, and wishlist.
"""

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Sum
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    """Product category (e.g., Oversized T-Shirts, Hoodies, Cargos)."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    """Core clothing product item."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    size_chart = models.TextField(
        blank=True,
        help_text='Optional size guide details (e.g., Chest / Length measurements).',
    )
    is_bestseller = models.BooleanField(default=False)
    is_new_arrival = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('store:product_detail', kwargs={'slug': self.slug})

    @property
    def primary_image(self):
        """Return the primary ProductImage or the first available image."""
        img = self.images.filter(is_primary=True).first()
        return img or self.images.first()

    @property
    def total_stock(self):
        """Return total stock across all size/color variants."""
        agg = self.variants.aggregate(total=Sum('stock_quantity'))
        return agg['total'] or 0

    @property
    def average_rating(self):
        """Return rounded average rating from verified reviews."""
        agg = self.reviews.aggregate(avg=Avg('rating'))
        return round(agg['avg'], 1) if agg['avg'] is not None else None

    @property
    def available_sizes(self):
        """Return distinct sizes with stock > 0, ordered logically."""
        size_order = {'XS': 1, 'S': 2, 'M': 3, 'L': 4, 'XL': 5, 'XXL': 6}
        sizes = (
            self.variants.filter(stock_quantity__gt=0)
            .values_list('size', flat=True)
            .distinct()
        )
        return sorted(sizes, key=lambda s: size_order.get(s, 99))

    @property
    def available_colors(self):
        """Return distinct (color, color_hex) pairs for this product."""
        return (
            self.variants.values('color', 'color_hex')
            .distinct()
            .order_by('color')
        )

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    """Multiple product images with optional primary flag and ordering."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-is_primary', 'display_order', 'id']

    def __str__(self):
        return f'{self.product.name} Image #{self.id}'


class ProductVariant(models.Model):
    """Size and color variant with individual SKU and stock quantity."""

    SIZE_CHOICES = [
        ('XS', 'XS'),
        ('S', 'S'),
        ('M', 'M'),
        ('L', 'L'),
        ('XL', 'XL'),
        ('XXL', 'XXL'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='variants',
    )
    size = models.CharField(max_length=10, choices=SIZE_CHOICES)
    color = models.CharField(max_length=50)
    color_hex = models.CharField(
        max_length=7,
        default='#111111',
        help_text='Hex color code for UI swatch (e.g., #111111).',
    )
    sku = models.CharField(max_length=64, unique=True)
    stock_quantity = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('product', 'size', 'color')
        ordering = ['color', 'size']

    @property
    def is_in_stock(self):
        return self.stock_quantity > 0

    def __str__(self):
        return f'{self.product.name} ({self.size} / {self.color})'


class Review(models.Model):
    """Verified-purchaser-only product review and rating."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    title = models.CharField(max_length=120)
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('product', 'user')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.product.name} - {self.rating}★ by {self.user.username}'


class WishlistItem(models.Model):
    """Saved wishlist item for logged-in customers."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='wishlist_items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wishlisted_by',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} -> {self.product.name}'
