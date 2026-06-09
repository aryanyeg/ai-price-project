# ai_price/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Page Views
    path('input/', views.input_page, name='input_price_url'),
    path('dashboard/', views.dashboard_result, name='dashboard_result_url'),

    # API Endpoints
    path('api/analyze/', views.analyze_product_api, name='api_analyze_product'),
    path('api/revise/', views.revise_product_api, name='api_revise_product'),

    # New Feedback Endpoint
    path('api/feedback/', views.submit_feedback_api, name='api_feedback_product'),
]