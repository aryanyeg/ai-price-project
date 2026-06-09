from django.db import models
from account.models import User
from product.models import Product


class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر')
    is_pay = models.BooleanField(default=False, verbose_name='پرداخت شده')
    pay_date = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ پرداخت')

    def __str__(self):
        return str(self.user)

    class Meta:
        verbose_name = 'سفارش'
        verbose_name_plural = 'سفارشات'

    @property
    def total_price(self):
        total = 0
        for item in self.orderdetail_set.all():
            total += item.get_price_count
        return total


class OrderDetail(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='محصول')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, verbose_name='سفارش')
    count = models.PositiveIntegerField(verbose_name='تعداد')

    @property
    def get_price_count(self):
        return self.product.total_price * self.count

    def __str__(self):
        return str(self.order)

    class Meta:
        ordering = ['-id']
        verbose_name = 'جزئیات سفارش'
        verbose_name_plural = 'جزئیات سفارشات'
