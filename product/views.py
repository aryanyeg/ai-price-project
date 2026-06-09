from django.db.models import Count
from django.shortcuts import render, redirect
from django.views.generic import ListView, DetailView

from services.ai_review import get_product_review_summary
from .forms import ProductCommentForm
from .models import Product, ProductCategory, ProductBrand, ProductVisit
from services.http_services.object_visit import get_user_ip
from django.contrib import messages


class ProductListView(ListView):
    model = Product
    template_name = 'product/product_list.html'
    ordering = ['-id']
    context_object_name = 'products'
    paginate_by = 12

    def get_context_data(self, *args, **kwargs):
        context = super(ProductListView, self).get_context_data()
        context['categories'] = ProductCategory.objects.filter(parent=None)
        context['brands'] = ProductBrand.objects.all()
        return context

    def get_queryset(self):
        query = Product.published.all()
        category_name = self.kwargs.get('slug')
        brand_name = self.kwargs.get('br')
        if brand_name is not None:
            query = query.filter(brand__slug__iexact=brand_name)
            return query
        if category_name is not None:
            query = query.filter(category__slug__iexact=category_name)
            return query
        return query




class ProductDetailView(DetailView):
    template_name = 'product/product_detail.html'
    model = Product


def product_detail(request, slug):
    product = Product.published.get(slug=slug)

    # --- Visit Logic ---
    user_ip = get_user_ip(request)
    user_id = request.user.id if request.user.is_authenticated else None

    product_visited = ProductVisit.objects.filter(ip__iexact=user_ip, product_id=product.id).exists()
    if not product_visited:
        ProductVisit.objects.create(ip=user_ip, product_id=product.id, user_id=user_id)

    # --- Comment Submission Logic ---
    if request.method == 'POST':
        comment_form = ProductCommentForm(request.POST)
        if comment_form.is_valid():
            if request.user.is_authenticated:
                new_comment = comment_form.save(commit=False)
                new_comment.product = product
                new_comment.user = request.user
                new_comment.save()
                messages.success(request, 'نظر شما با موفقیت ثبت شد.')
                return redirect('product_details_url', slug=slug)
            else:
                messages.error(request, 'برای ثبت نظر باید وارد حساب کاربری شوید.')
    else:
        comment_form = ProductCommentForm()

    # --- Fetch Comments ---
    comments = product.comments.all().order_by('-create_date')
    comments_count = comments.count()

    # --- AI Summary Logic ---
    ai_summary = None
    if comments_count > 3:
        # Extract text from comments for the AI
        comments_text = [c.message for c in comments]
        # In a real production app, check if we have a cached summary first!
        try:
            ai_summary = get_product_review_summary(comments_text)
        except:
            pass  # Fail silently if AI service is down

    context = {
        'product': product,
        'comments': comments,
        'comments_count': comments_count,
        'comment_form': comment_form,
        'ai_summary': ai_summary,
    }

    # --- Admin Price Logic (Keep your existing code) ---
    if request.user.is_authenticated and (request.user.is_superuser or request.user.is_staff):
        try:
            from services.auto_price_check import check_product_price_status
            analysis_result = check_product_price_status(product)
            if analysis_result:
                context['price_analysis'] = analysis_result
        except ImportError:
            pass
        except Exception as e:
            print(f"Error in price analysis: {e}")

    return render(request, 'product/product_detail.html', context)
