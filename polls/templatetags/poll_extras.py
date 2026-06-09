from django import template
from jalali_date import date2jalali

register = template.Library()


@register.filter(name='get_persian_date')
def get_persian_date(date):
    return date2jalali(date).strftime('%Y/%m/%d')

@register.filter(name='get_separator_price')
def get_separator_price(price):
    try:
        # 1. Convert to integer (handles strings like "10000" or int inputs)
        value = int(price)
        # 2. Format with commas
        return '{:,}'.format(value) + ' تومان'
    except (ValueError, TypeError):
        # 3. Fallback if price is None, Empty String, or invalid
        return '0 تومان'