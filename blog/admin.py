from django.contrib import admin
from .models import Blog, BlogCategory, Tag, Comment


@admin.register(Comment)
class BlogCommentAdmin(admin.ModelAdmin):
    list_display = ('blog', 'main_comment', 'user', 'create_date')
    list_filter = ('create_date',)


@admin.register(Tag)
class BlogTagAdmin(admin.ModelAdmin):
    list_display = ('title', 'create_date', 'update_date')
    list_filter = ('create_date', 'update_date')
    search_fields = ('title',)


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'create_date', 'update_date')
    list_filter = ('create_date', 'update_date')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'create_date', 'update_date')
    list_filter = ('status', 'create_date', 'update_date')
    search_fields = ('title', 'short_description', 'description')
    list_editable = ('status',)
    prepopulated_fields = {'slug': ('title',)}
    raw_id_fields = ('category',)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
            return super().save_model(request, obj, form, change)
