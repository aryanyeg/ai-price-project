from django.db import models
from ckeditor_uploader.fields import RichTextUploadingField
from django.urls import reverse
from account.models import User


class ProductCategory(models.Model):
    parent = models.ForeignKey('self', on_delete=models.DO_NOTHING, verbose_name='دسته بندی اصلی', null=True,
                               blank=True)
    name = models.CharField(max_length=100, unique=True, verbose_name="عنوان دسته بندی", db_index=True)
    slug = models.SlugField(allow_unicode=True, unique=True, max_length=500, verbose_name="عنوان دسته بندی در url")
    image = models.ImageField(upload_to='product_category', verbose_name="تصویر دسته بندی اصلی", null=True, blank=True,
                              help_text='تصاویر دسته بندیه ها در سایز 160*166 پیکسل باشد')
    create_date = models.DateTimeField(auto_now_add=True, editable=False, verbose_name='تاریخ ثبت دسته بندی')
    update_date = models.DateTimeField(auto_now=True, editable=False, verbose_name='تاریخ بروزرسانی دسته بندی')

    def get_absolute_url(self):
        return reverse('category_url', kwargs={'slug': self.slug})

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "دسته بندی"
        verbose_name_plural = "دسته بندی ها"


class ProductBrand(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="عنوان برند", db_index=True)
    slug = models.SlugField(allow_unicode=True, unique=True, max_length=500, verbose_name="عنوان برند در url")

    def get_absolute_url(self):
        return reverse('brand_url', kwargs={'br': self.slug})

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "برند"
        verbose_name_plural = "برند ها"


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status=Product.Status.PUBLISHED)


class Product(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DF', 'پیش نویس'
        PUBLISHED = 'PB', 'انتشار'

    name = models.CharField(max_length=200, verbose_name='نام محصول', db_index=True, unique=True)
    status = models.CharField(max_length=2, choices=Status.choices, default=Status.DRAFT, verbose_name='وضعیت انتشار')
    category = models.ManyToManyField(ProductCategory, related_name='product_categories', blank=True,
                                      verbose_name='دسته بندی های محصول')
    brand = models.ManyToManyField(ProductBrand, related_name='product_brand', blank=True,
                                   verbose_name='برند محصول')
    slug = models.SlugField(max_length=300, allow_unicode=True, verbose_name='عنوان محصول در url')
    amount = models.PositiveIntegerField(verbose_name='موجودی')
    price = models.PositiveIntegerField(verbose_name='قیمت محصول')
    discount = models.PositiveIntegerField(verbose_name='تخفیف', null=True, blank=True)
    total_price = models.PositiveIntegerField(verbose_name='قیمت نهایی تکی محصول', null=True, blank=True)
    image = models.ImageField(upload_to='product', verbose_name='تصویر شاخص')
    short_description = RichTextUploadingField(verbose_name='توضیح کوتاه')
    description = RichTextUploadingField(verbose_name='توضیح کامل محصول')
    create_date = models.DateTimeField(auto_now_add=True, editable=False, verbose_name='تاریخ ثبت محصول')
    update_date = models.DateTimeField(auto_now=True, editable=False, verbose_name='تاریخ بروزرسانی محصول')
    objects = models.Manager()
    published = PublishedManager()

    def get_absolute_url(self):
            return reverse('product_details_url', kwargs={'slug': self.slug})

    @property
    def total_price(self):
        if self.discount:
            diff = int(self.price * self.discount / 100)
            total_price = int(self.price - diff)
            return total_price
        else:
            return self.price

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-create_date']
        verbose_name = 'محصول'
        verbose_name_plural = 'محصولات'


class ProductVisit(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='محصول')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر', null=True, blank=True)
    ip = models.CharField(max_length=20, verbose_name='IP')
    visit_date = models.DateTimeField(auto_now_add=True, editable=False, verbose_name='تاریخ بازدید')

    def __str__(self):
        return '{},{}'.format(self.product, self.ip)

    class Meta:
        verbose_name = 'بازدید'
        verbose_name_plural = 'بازدیدها'


# models.py (Add to bottom)
from django.core.validators import MinValueValidator, MaxValueValidator


class ProductComment(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='comments', verbose_name='محصول')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies',
                               verbose_name='والد')
    message = models.TextField(verbose_name='متن نظر')
    create_date = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    # Optional: If you want star ratings (1-5)
    score = models.IntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='امتیاز'
    )

    def __str__(self):
        return f"{self.user} - {self.product}"

    class Meta:
        verbose_name = 'نظر محصول'
        verbose_name_plural = 'نظرات محصولات'
        ordering = ['-create_date']
