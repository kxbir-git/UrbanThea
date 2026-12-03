"""
Admin configuration for customer orders and order line items.
"""

from django.contrib import admin

from urbanthread.admin_site import admin_site
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    """Read-only inline displaying purchased items on an order."""

    model = OrderItem
    extra = 0
    readonly_fields = (
        'product',
        'variant',
        'product_name',
        'size',
        'color',
        'unit_price',
        'quantity',
        'line_total',
    )
    can_delete = False


@admin.register(Order, site=admin_site)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'full_name',
        'email',
        'total_amount',
        'payment_status',
        'status',
        'created_at',
    )
    list_filter = ('status', 'payment_status', 'created_at')
    search_fields = ('order_number', 'full_name', 'email', 'stripe_session_id')
    list_editable = ('status',)
    readonly_fields = (
        'order_number',
        'user',
        'stripe_session_id',
        'subtotal',
        'shipping_cost',
        'total_amount',
        'created_at',
        'updated_at',
    )
    inlines = [OrderItemInline]
    actions = ['mark_processing', 'mark_shipped', 'mark_delivered']

    @admin.action(description='Mark selected orders as Processing')
    def mark_processing(self, request, queryset):
        queryset.update(status=Order.STATUS_PROCESSING)

    @admin.action(description='Mark selected orders as Shipped')
    def mark_shipped(self, request, queryset):
        queryset.update(status=Order.STATUS_SHIPPED)

    @admin.action(description='Mark selected orders as Delivered')
    def mark_delivered(self, request, queryset):
        queryset.update(status=Order.STATUS_DELIVERED)
