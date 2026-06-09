from django.contrib import admin
from .models import Product, ProductCategory, ProductBrand, ProductVisit


@admin.register(ProductVisit)
class ProductVisitAdmin(admin.ModelAdmin):
    list_display = ('ip', 'product', 'visit_date')


@admin.register(ProductBrand)
class ProductBrandAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'create_date', 'update_date')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'status', 'discount', 'total_price', 'amount', 'create_date', 'update_date')
    list_editable = ('price', 'status', 'discount', 'amount')
    list_filter = ('name', 'price', 'discount', 'create_date', 'update_date')
    search_fields = ('name',)
    prepopulated_fields = {"slug": ("name",)}
