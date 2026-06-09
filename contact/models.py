from django.db import models


class Contact(models.Model):
    full_name = models.CharField(max_length=150, verbose_name='نام و نام خانوادگی')
    email = models.EmailField(max_length=150, verbose_name='ایمیل')
    mobile = models.CharField(max_length=11, verbose_name='شماره همراه')
    subject = models.CharField(max_length=150, verbose_name='موضوع پیام')
    message = models.TextField(verbose_name='متن پیام')
    create_date = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ دریافت پیام')
    update_date = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی پیام')
    admin_response = models.TextField(verbose_name='پاسخ مدیر سایت')
    is_response = models.BooleanField(default=False, verbose_name='پاسخ داده شده')

    def __str__(self):
        return self.full_name

    class Meta:
        verbose_name = 'تماس با ما'
        verbose_name_plural = 'لیست تماس با ما'
