from django.contrib.auth import login, logout
from django.http import Http404, HttpRequest
from django.shortcuts import render, redirect
from django.utils.crypto import get_random_string
from django.views import View
from .forms import RegisterForm, LoginForm, ForgetPasswordForm, AssignNewPasswordForm
from .models import User
from services.email_service import send_email


def user_login(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            email = data['email'].lower()
            password = data['password']
            user: User = User.objects.filter(email__iexact=email).first()
            if user is not None:
                if user.is_active:
                    if user.check_password(password):
                        login(request, user)
                        return redirect('dashboard_url')
                    else:
                        form.add_error('password', 'ایمیل یا کلمه عبور اشتباه است')
                else:
                    form.add_error('email', 'حساب کاربری شما فعال نیست')
    else:
        form = LoginForm()
    context = {'form': form}
    return render(request, 'account/login.html', context)


def register_user(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            user: bool = User.objects.filter(email=email).exists()
            if user:
                form.add_error('email', 'ایمیل وارد شده قبلا ثبت شده است')
            else:
                new_user: User = User(email=email, is_active=False, username=email,
                                      email_active_code=get_random_string(72))
                new_user.set_password(password)
                new_user.save()
                send_email('فعالسازی حساب کاربری', new_user.email, {'user': new_user}, 'emails/active_account.html')
                url = request.META.get('HTTP_REFERER')
                return redirect(url)
    else:
        form = RegisterForm()
    context = {
        'form': form
    }
    return render(request, 'account/register.html', context)


def log_out(request):
    logout(request)
    return redirect('home_url')


class ActivateAccountView(View):
    def get(self, request, active_code):
        user: User = User.objects.filter(email_active_code__iexact=active_code).first()
        if user is not None:
            if not user.is_active:
                user.is_active = True
                user.email_active_code = get_random_string(72)
                user.save()
                return redirect('user_login_url')
            else:
                return redirect('user_login_url')
        else:
            return Http404


class ForgetPasswordView(View):
    def get(self, request: HttpRequest):
        form = ForgetPasswordForm()
        context = {
            'form': form
        }
        return render(request, 'account/forget_password.html', context)

    def post(self, request):
        # url = request.META.get('HTTP_REFERER')
        form = ForgetPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            print(email)
            user: User = User.objects.filter(email__iexact=email).first()
            if user is not None:
                send_email('ایجاد کلمه عبور جدید', user.email, {'user': user}, 'emails/assign_new_password.html')
                # todo : show message to user with SWEET ALERT
                return redirect('user_login_url')
        context = {
            'form': form
        }
        return render(request, 'account/forget_password.html', context)


class AssignNewPasswordView(View):
    def get(self, request: HttpRequest, active_code):
        user: User = User.objects.filter(email_active_code__iexact=active_code).first()
        if user is None:
            return redirect('user_register_url')
        form = AssignNewPasswordForm()
        context = {
            'form': form
        }
        return render(request, 'account/assign_new_password.html', context)

    def post(self, request: HttpRequest, active_code):
        form = AssignNewPasswordForm(request.POST)
        user: User = User.objects.filter(email_active_code__iexact=active_code).first()
        if form.is_valid():
            if user is None:
                return redirect('user_register_url')
            else:
                new_pass = form.cleaned_data.get('new_password')
                user.set_password(new_pass)
                user.email_active_code = get_random_string(72)
                user.is_active = True
                user.save()
                return redirect('user_login_url')
        else:
            context = {
                'form': form,
                'user': user
            }
            return render(request, 'account/assign_new_password.html', context)
