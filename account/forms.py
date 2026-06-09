from django import forms


class RegisterForm(forms.Form):
    email = forms.CharField(
        label='ایمیل',
        widget=forms.EmailInput(attrs={
            'class': 'form-control'
        })
    )
    password = forms.CharField(
        label='کلمه عبور',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control'
        })
    )
    confirm_password = forms.CharField(
        label='تکرار کلمه عبور',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control'
        })
    )

    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password != confirm_password:
            raise forms.ValidationError('کلمه عبور با تکرار آن مطابقت ندارد')
        else:
            return confirm_password


class LoginForm(forms.Form):
    email = forms.CharField(
        label='ایمیل',
        widget=forms.EmailInput(attrs={
            'class': 'form-control'
        })
    )
    password = forms.CharField(
        label='کلمه عبور',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control'
        })
    )


class ForgetPasswordForm(forms.Form):
    email = forms.CharField(
        label='ایمیل',
        widget=forms.EmailInput(attrs={
            'class': 'form-control'
        })
    )


class AssignNewPasswordForm(forms.Form):
    new_password = forms.CharField(
        label='کلمه عبور جدید',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control'
        })
    )
    confirm_new_password = forms.CharField(
        label='تکرار کلمه عبور جدید',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control'
        })
    )

    def clean_confirm_password(self):
        new_password = self.cleaned_data.get('password')
        new_confirm_password = self.cleaned_data.get('confirm_password')
        if new_password != new_confirm_password:
            raise forms.ValidationError('کلمه عبور با تکرار آن مطابقت ندارد')
        else:
            return new_confirm_password
