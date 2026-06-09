from django.db import models
from django.urls import reverse

from account.models import User


class BlogCategory(models.Model):
    parent = models.ForeignKey('self', on_delete=models.DO_NOTHING, verbose_name='دسته بندی اصلی', null=True,
                               blank=True)
    name = models.CharField(max_length=100, unique=True, verbose_name="عنوان دسته بندی", db_index=True)
    slug = models.SlugField(allow_unicode=True, unique=True, max_length=500, verbose_name="عنوان دسته بندی در url")
    create_date = models.DateTimeField(auto_now_add=True, editable=False, verbose_name='تاریخ ثبت دسته بندی')
    update_date = models.DateTimeField(auto_now=True, editable=False, verbose_name='تاریخ بروزرسانی دسته بندی')

    def get_absolute_url(self):
        return reverse('blog_detail_url', kwargs={'slug': self.slug})

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['create_date']
        verbose_name = "دسته بندی"
        verbose_name_plural = "دسته بندی ها"


class Tag(models.Model):
    title = models.CharField(max_length=300, verbose_name='عنوان تگ')
    slug = models.SlugField(allow_unicode=True, unique=True, max_length=500, verbose_name="عنوان تگ در url")
    create_date = models.DateTimeField(auto_now_add=True, editable=False, verbose_name='تاریخ ثبت تگ')
    update_date = models.DateTimeField(auto_now=True, editable=False, verbose_name='تاریخ بروزرسانی تگ')

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-create_date']
        verbose_name = "تگ"
        verbose_name_plural = "تگ ها"


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status=Blog.Status.PUBLISHED)


class Blog(models.Model):
    class Status(models.TextChoices):
        PUBLISHED = 'PB', 'انتشار'
        DRAFT = 'DF', 'پیش نویس'

    title = models.CharField(max_length=200, unique=True, verbose_name='عنوان مقاله', db_index=True)
    slug = models.SlugField(allow_unicode=True, max_length=500, verbose_name='عنوان در url')
    category = models.ManyToManyField(BlogCategory, related_name='blog_category', verbose_name='دسته بندی', blank=True)
    tag = models.ManyToManyField(Tag, verbose_name='تگ مقاله', related_name='blog_tags', blank=True)
    author = models.ForeignKey(User, on_delete=models.DO_NOTHING, verbose_name='نویسنده', related_name='blog_author',
                               null=True, blank=True)
    status = models.CharField(choices=Status.choices, default=Status.DRAFT, max_length=2)
    image = models.ImageField(upload_to='blog', verbose_name='تصویر شاخص')
    short_description = models.TextField(verbose_name='توضیح کوتاه')
    description = models.TextField(verbose_name='متن مقاله')
    create_date = models.DateTimeField(auto_now_add=True, editable=False, verbose_name='تاریخ انتشار')
    update_date = models.DateTimeField(auto_now=True, editable=False, verbose_name='تاریخ بروزرسانی')
    objects = models.Manager()
    published = PublishedManager()

    def get_absolute_url(self):
        return reverse('blog_detail_url', kwargs={'slug': self.slug})

    def __str__(self):
        return self.title

    class Meta:
        ordering = ('create_date',)
        verbose_name = 'مقاله'
        verbose_name_plural = 'مقالات'


class Comment(models.Model):
    main_comment = models.ForeignKey('self', on_delete=models.CASCADE, verbose_name='نظر اصلی', null=True, blank=True)
    blog = models.ForeignKey(Blog, on_delete=models.CASCADE, verbose_name='مقاله')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر')
    comment_text = models.TextField(verbose_name='متن نظر')
    create_date = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت نظر', editable=False)

    def __str__(self):
        return '{}, {}'.format(self.blog, self.user)

    class Meta:
        ordering = ['-create_date']
        verbose_name = 'نظر'
        verbose_name_plural = 'نظرات'
