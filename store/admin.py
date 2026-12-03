"""
Admin configuration for store catalog, variants, images, reviews, and wishlist.
"""

from django.contrib import admin
from django.utils.html import format_html

from urbanthread.admin_site import admin_site
from .models import Category, Product, ProductImage, ProductVariant, Review, WishlistItem


class ProductImageInline(admin.TabularInline):
    """Inline editor for uploading multiple product images."""

    model = ProductImage
    extra = 2
    fields = ('image', 'alt_text', 'is_primary', 'display_order')


class ProductVariantInline(admin.TabularInline):
    """Inline editor for managing size/color variants and stock quantities."""

    model = ProductVariant
    extra = 3
    fields = ('size', 'color', 'color_hex', 'sku', 'stock_quantity')


@admin.register(Category, site=admin_site)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product, site=admin_site)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'price',
        'total_stock_display',
        'is_bestseller',
        'is_new_arrival',
        'is_active',
    )
    list_filter = ('category', 'is_bestseller', 'is_new_arrival', 'is_active')
    search_fields = ('name', 'description', 'variants__sku')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('price', 'is_bestseller', 'is_new_arrival', 'is_active')
    inlines = [ProductImageInline, ProductVariantInline]

    def total_stock_display(self, obj):
        total = obj.total_stock
        if total <= 5:
            return format_html(
                '<span style="color:#dc3545;font-weight:bold;">{} (Low)</span>',
                total,
            )
        return total

    total_stock_display.short_description = 'Total Stock'


@admin.register(Review, site=admin_site)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        'product',
        'user',
        'rating',
        'title',
        'is_verified_purchase',
        'created_at',
    )
    list_filter = ('rating', 'is_verified_purchase', 'created_at')
    search_fields = ('product__name', 'user__username', 'title', 'comment')
    readonly_fields = ('created_at',)


@admin.register(WishlistItem, site=admin_site)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')
