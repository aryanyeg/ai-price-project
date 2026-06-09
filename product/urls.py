from django.urls import path
from . import views

urlpatterns = [
    path('products/', views.ProductListView.as_view(), name='product_list_url'),
    path('detail/<str:slug>/', views.product_detail, name='product_details_url'),
    path('category/<str:slug>/', views.ProductListView.as_view(), name='category_url'),
    path('brand/<str:br>/', views.ProductListView.as_view(), name='brand_url'),
]
