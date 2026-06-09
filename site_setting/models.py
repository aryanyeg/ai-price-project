from django.db import models


class SiteSetting(models.Model):
    title = models.CharField(max_length=100, verbose_name='عنوان سایت', db_index=True)
    slogan = models.CharField(max_length=50, verbose_name='شعار', db_index=True)
    phone = models.CharField(max_length=11, verbose_name='تلفن ثابت', help_text='بعنوان مثال: 02156363151')
    mobile = models.CharField(max_length=11, verbose_name='تلفن همراه')
    address = models.CharField(max_length=200, verbose_name='آدرس')
    logo = models.ImageField(upload_to='site_logo', verbose_name='لوگوی اصلی')
    logo_footer = models.ImageField(upload_to='site_logo', verbose_name='لوگوی فوتر سایت', null=True, blank=True)
    logo_favicon = models.ImageField(upload_to='site_logo', verbose_name='فاو آیکون سایت',
                                     help_text='فاو آیکون ، آیکون نمایش داده شده در عنوان بالای مرورگر میباشد',
                                     null=True, blank=True)
    about_site = models.TextField(verbose_name='درباره سایت', db_index=True)
    copy_right_text = models.TextField(verbose_name='متن کپی رایت', db_index=True)
    map_url = models.CharField(verbose_name='آدرس نقشه فروشگاه در گوگل مپ', max_length=1000,
                               help_text='آدرس گوگل مپ را کامل و بهمراه تگ ifram قرار دهید')
    email = models.CharField(max_length=500, verbose_name='ایمیل', db_index=True)
    instagram_url = models.CharField(max_length=200, verbose_name='لینک اینستاگرام')
    is_default_setting = models.BooleanField(default=False, verbose_name='پیش فرض')

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = 'تنظیمات سایت'
        verbose_name_plural = 'لیست تنظیمات سایت'
