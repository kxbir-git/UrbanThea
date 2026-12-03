"""
Custom Django AdminSite for UrbanThread with superuser-only access and analytics.
"""

from django.conf import settings
from django.contrib.admin import AdminSite
from django.contrib.auth.models import Group, User
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.db.models import Sum


class UrbanThreadAdminSite(AdminSite):
    """Superuser-only AdminSite featuring store analytics on the dashboard."""

    site_header = 'UrbanThread Administration'
    site_title = 'UrbanThread Admin'
    index_title = 'Store Operations & Analytics'

    def has_permission(self, request):
        """Restrict admin access strictly to active superusers."""
        return bool(
            request.user
            and request.user.is_active
            and request.user.is_superuser
        )

    def index(self, request, extra_context=None):
        """Inject total sales, order counts, and low-stock alerts into dashboard."""
        from orders.models import Order
        from store.models import ProductVariant

        paid_orders = Order.objects.filter(payment_status=Order.PAYMENT_PAID)
        total_sales = paid_orders.aggregate(total=Sum('total_amount'))['total'] or 0
        total_orders = Order.objects.count()
        processing_orders = Order.objects.filter(
            status=Order.STATUS_PROCESSING
        ).count()
        shipped_orders = Order.objects.filter(
            status=Order.STATUS_SHIPPED
        ).count()
        delivered_orders = Order.objects.filter(
            status=Order.STATUS_DELIVERED
        ).count()

        low_stock_threshold = getattr(settings, 'LOW_STOCK_THRESHOLD', 5)
        low_stock_variants = (
            ProductVariant.objects.select_related('product')
            .filter(stock_quantity__lte=low_stock_threshold)
            .order_by('stock_quantity', 'product__name')[:15]
        )

        recent_orders = Order.objects.all()[:5]

        context = {
            'total_sales': total_sales,
            'total_orders': total_orders,
            'processing_orders': processing_orders,
            'shipped_orders': shipped_orders,
            'delivered_orders': delivered_orders,
            'low_stock_variants': low_stock_variants,
            'low_stock_threshold': low_stock_threshold,
            'recent_orders': recent_orders,
        }
        if extra_context:
            context.update(extra_context)
        return super().index(request, extra_context=context)


admin_site = UrbanThreadAdminSite(name='urbanthread_admin')
admin_site.register(User, UserAdmin)
admin_site.register(Group, GroupAdmin)
