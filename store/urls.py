from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('brand/<slug:slug>/', views.brand_detail, name='brand'),

    path('product/<int:pk>/', views.product_detail, name='product'),

    path(
        'product/<int:pk>/add-to-cart/',
        views.add_to_cart,
        name='add_to_cart'
    ),

    path('cart/', views.cart, name='cart'),

    path(
        'cart/remove/<int:pk>/',
        views.remove_from_cart,
        name='remove_from_cart'
    ),

    path(
        'cart/update/<int:pk>/',
        views.update_cart_quantity,
        name='update_cart_quantity'
    ),

    path(
        'order/place/',
        views.place_order,
        name='place_order'
    ),
path(
    'order/success/<int:pk>/',
    views.order_success,
    name='order_success'
),
path(
    'print-orders/',
    views.print_orders,
    name='print_orders'
),
]