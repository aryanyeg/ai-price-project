from django.db.models import Count
from django.shortcuts import render
from django.views.generic import TemplateView, ListView
from order.models import OrderDetail, Order
from product.models import Product, ProductCategory
from site_setting.models import SiteSetting
from django.db.models import Q


class HomeView(TemplateView):
    template_name = 'home/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data()
        context['products'] = Product.published.all().order_by('-id')[:8]
        context['max_products_visit'] = Product.published.annotate(visit_count=Count('productvisit')).order_by(
            '-visit_count').all()[:10]
        categories = ProductCategory.objects.annotate(products_count=Count('product_categories')).filter(
            parent=None, products_count__gt=0)[:6]
        categories_products = []
        for category in categories:
            item = {
                'id': category.id,
                'name': category.name,
                'image': category.image,
                'get_absolute_url': category.get_absolute_url,
                'products': category.product_categories.all()[:6]
            }
            categories_products.append(item)
        context['categories_products'] = categories_products
        return context


class SearchResultsView(ListView):
    model = Product
    template_name = 'home/search_result_page.html'

    def get_queryset(self):
        query = self.request.GET.get('q')
        if query:
            return Product.objects.filter(
                Q(name__icontains=query) |
                Q(category__name__icontains=query) |
                Q(brand__name__icontains=query)
            ).order_by('-id')
        return Product.objects.none()


def site_header(request):
    site_settings = SiteSetting.objects.filter(is_default_setting=True).first()

    if request.user.is_authenticated:
        # FIX: Use .filter().first() instead of .get() to prevent crashes
        user_orders = Order.objects.prefetch_related('orderdetail_set').filter(
            is_pay=False,
            user_id=request.user.id
        ).first()

        # Check if order exists before counting
        if user_orders:
            cart_pr_count = user_orders.orderdetail_set.count()
        else:
            cart_pr_count = 0

        context = {
            'site_settings': site_settings,
            'user_orders': user_orders,
            'cart_pr_count': cart_pr_count,
        }
        return render(request, 'shared/site_header.html', context)

    context = {
        'site_settings': site_settings,
    }
    return render(request, 'shared/site_header.html', context)


def site_footer(request):
    site_settings = SiteSetting.objects.filter(is_default_setting=True).first()
    context = {
        'site_settings': site_settings,
    }
    return render(request, 'shared/site_footer.html', context)