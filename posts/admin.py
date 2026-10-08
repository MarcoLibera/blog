from django.contrib import admin
from .models import Post, ImagePost, Tag

# Class to display ImagePost inline in the Post admin page
class ImagePostInline(admin.TabularInline):
    model = ImagePost
    extra = 0


# Register your models here.
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    inlines = [ImagePostInline]
    autocomplete_fields = ("tags",)

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["name"]