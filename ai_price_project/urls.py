from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from erfan_project import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('home.urls')),
    path('', include('blog.urls')),
    path('', include('account.urls')),
    path('', include('contact.urls')),
    path('', include('order.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('', include('product.urls')),
    path('pricing/', include('ai_price.urls')),
    path('ckeditor/', include('ckeditor_uploader.urls')),
]
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
