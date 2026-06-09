from django.contrib import admin
from .models import SiteSetting


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_default_setting', 'phone', 'mobile', 'email')
    list_editable = ('is_default_setting', 'phone', 'mobile', 'email')
