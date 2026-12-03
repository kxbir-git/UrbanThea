"""
URL routes for the orders and checkout app.
"""

from django.urls import path

from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout_view, name='checkout'),
    path('payment/<str:order_number>/', views.payment_view, name='payment'),
    path('success/<str:order_number>/', views.order_success_view, name='success'),
    path('cancel/<str:order_number>/', views.order_cancel_view, name='cancel'),
]
