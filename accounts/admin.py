"""
Admin configuration for UserProfile and saved customer Addresses.
"""

from django.contrib import admin

from urbanthread.admin_site import admin_site
from .models import Address, UserProfile


@admin.register(UserProfile, site=admin_site)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'newsletter_opt_in', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone')


@admin.register(Address, site=admin_site)
class AddressAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'full_name',
        'city',
        'state',
        'country',
        'is_default',
    )
    list_filter = ('country', 'is_default')
    search_fields = ('user__username', 'full_name', 'city', 'postal_code')
