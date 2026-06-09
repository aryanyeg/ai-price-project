from django.urls import path
from . import views

urlpatterns = [
    path('add-to-order', views.add_to_order, name='add_to_order_url'),
    path('user-cart/', views.user_cart, name='user_cart_url'),
    path('remove-product', views.remove_pr_from_order, name='remove_product'),
    path('change-item-count', views.change_order_item_count, name='change_order_count_url'),
    path('request/<int:price>/', views.send_request, name='request'),
    path('verify/', views.verify, name='verify'),
]
