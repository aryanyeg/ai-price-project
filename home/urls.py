from django.urls import path
from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home_url'),
    path('search/', views.SearchResultsView.as_view(), name='search_result_url'),
]
