from django.urls import path
from . import views

urlpatterns = [
    path('blogs/', views.BlogListView.as_view(), name='blog_list_url'),
    path('blog-detail/<str:slug>/', views.BlogDetailView.as_view(), name='blog_detail_url'),
    path('add_comment', views.add_comment, name='add_comment_url'),
]
