from django.db.models import Count
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.generic import ListView, DetailView
from blog.models import Blog, BlogCategory, Tag, Comment


class BlogListView(ListView):
    model = Blog
    template_name = 'blog/blog_list.html'
    context_object_name = 'blogs'

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data()
        context['blog_categories'] = BlogCategory.objects.filter(parent=None).annotate(cat_count=Count('blog_category'))
        return context

    def get_queryset(self):
        queryset = Blog.published.all().order_by('-id')
        return queryset


class BlogDetailView(DetailView):
    model = Blog
    template_name = 'blog/blog_detail.html'
    context_object_name = 'blog'

    def get_context_data(self, **kwargs):
        context = super().get_context_data()
        blog = self.object
        context['tags'] = Tag.objects.filter(blog_tags=blog.id)
        context['comments'] = Comment.objects.filter(blog=blog.id, main_comment=None).prefetch_related(
            'main_comment__blog').all()
        context['comments_count'] = Comment.objects.filter(blog_id=blog.id).count()
        context['related_blogs'] = Blog.objects.filter().all()[:4]
        return context


def add_comment(request: HttpRequest):
    comment = request.GET.get('comment')
    blog_id = request.GET.get('blogId')
    parent_id = request.GET.get('parentId')
    comment = Comment(blog_id=blog_id, comment_text=comment, user_id=request.user.id, main_comment_id=parent_id)
    comment.save()
    comments = Comment.objects.filter(blog=blog_id, main_comment=None).prefetch_related(
        'main_comment__blog').all()
    comments_count = Comment.objects.filter(blog_id=blog_id).count()
    context = {
        'comments': comments,
        'comments_count': comments_count
    }
    return render(request, 'blog/components/blog_comment_component.html', context)
    # return JsonResponse({
    #     'status': 'success',
    # })
