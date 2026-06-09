from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    mobile = models.CharField(max_length=11, verbose_name='تلفن همراه', null=True, blank=True)
    biography = models.TextField(verbose_name='بیوگرافی کاربر', null=True, blank=True)
    avatar = models.ImageField(upload_to='profile', verbose_name='تصویر پروفایل کاربر', null=True, blank=True)
    address = models.TextField(verbose_name='نشانی', null=True, blank=True)
    email_active_code = models.CharField(max_length=100, verbose_name='کد فعالسازی حساب کاربری')

    def __str__(self):
        if self.first_name and self.last_name == '':
            return self.email
        else:
            return self.get_full_name()

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'
