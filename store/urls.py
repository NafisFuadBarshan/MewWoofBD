from django.urls import path

from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("contact/", views.contact, name="contact"),
    path("product/<slug:slug>/", views.product_detail, name="product"),
    path("cart/", views.cart_summary, name="cart"),
    path("cart/add/<slug:slug>/", views.add_to_cart, name="add_to_cart"),
    path("cart/remove/<slug:slug>/", views.remove_from_cart, name="remove_from_cart"),
    path("cart/increase/<slug:slug>/", views.change_quantity, {"action": "increase"}, name="increase_quantity"),
    path("cart/decrease/<slug:slug>/", views.change_quantity, {"action": "decrease"}, name="decrease_quantity"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<int:pk>/confirmed/", views.order_confirmation, name="order_confirmation"),
    path("orders/", views.my_orders, name="my_orders"),
]
