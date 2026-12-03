"""
URL routes for the UrbanThread storefront app.
"""

from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = 'store'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('shop/', views.product_list_view, name='product_list'),
    path('product/<slug:slug>/', views.product_detail_view, name='product_detail'),
    path(
        'product/<slug:slug>/review/',
        views.submit_review_view,
        name='submit_review',
    ),
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path(
        'wishlist/toggle/<int:product_id>/',
        views.toggle_wishlist_view,
        name='toggle_wishlist',
    ),
    path(
        'about/',
        TemplateView.as_view(template_name='store/about.html'),
        name='about',
    ),
    path('contact/', views.contact_view, name='contact'),
    path(
        'faqs/',
        TemplateView.as_view(template_name='store/faqs.html'),
        name='faqs',
    ),
    path(
        'return-policy/',
        TemplateView.as_view(template_name='store/return_policy.html'),
        name='return_policy',
    ),
]
