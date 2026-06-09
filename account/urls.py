from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.user_login, name='user_login_url'),
    path('register/', views.register_user, name='user_register_url'),
    path('logout/', views.log_out, name='logout_url'),
    path('activate-account/<active_code>', views.ActivateAccountView.as_view(), name='activate_account_url'),
    path('forget-password/', views.ForgetPasswordView.as_view(), name='forget_password_url'),
    path('assign-new-password/<active_code>', views.AssignNewPasswordView.as_view(), name='assign_new_password_url'),
]
