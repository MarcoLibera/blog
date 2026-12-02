from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.core.paginator import Paginator
from .models import Post

# Create your views here.
def index(request):
    posts = Post.objects.order_by("-date_created").filter(published=True).prefetch_related("tags")
    featured = posts.filter(title="Deploying Django application on AWS").first()
    entries = posts.exclude(pk=featured.pk) if featured else posts
    paginator = Paginator(entries, 10)
    entries = paginator.get_page(1) # Default to the first page of entries

    return render(request, "posts/home.html", {
        "featured": featured,
        "entries": entries,
        # "now_learning": ["network security fundamentals", "a side project in Python"],
    })

def get_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if not post.published:
        return HttpResponse(status=404)
    return render(request, "posts/post.html", {"post": post})


def about(request):
    return render(request, "posts/about.html", {})

def all_posts(request, page=1):
    entries = Post.objects.order_by("-date_created").filter(published=True).prefetch_related("tags")
    paginator = Paginator(entries, 10)
    entries_page = paginator.get_page(page)
    return render(request, "posts/all_posts.html", {"entries": entries_page})