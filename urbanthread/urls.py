"""
Root URL configuration for UrbanThread.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from urbanthread.admin_site import admin_site

urlpatterns = [
    path('admin/', admin_site.urls),
    path('cart/', include('cart.urls')),
    path('orders/', include('orders.urls')),
    path('accounts/', include('accounts.urls')),
    path('', include('store.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
