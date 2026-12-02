import uuid

from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.http import JsonResponse
from django.urls import path, reverse

from .models import Post, ImagePost, Tag
from .rendering import render_markdown
from .widgets import MarkdownEditorWidget

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
UPLOAD_FORMATS = {"JPEG": "jpg", "PNG": "png", "GIF": "gif", "WEBP": "webp"}


# Class to display ImagePost inline in the Post admin page
class ImagePostInline(admin.TabularInline):
    model = ImagePost
    extra = 0


# Register your models here.
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    inlines = [ImagePostInline]
    autocomplete_fields = ("tags",)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "content" in form.base_fields:
            form.base_fields["content"].widget = MarkdownEditorWidget(
                upload_url=reverse("admin:posts_post_upload_image"),
                preview_url=reverse("admin:posts_post_preview"),
                post_id=obj.pk if obj else None,
            )
        return form

    def get_urls(self):
        extra = [
            path("upload-image/", self.admin_site.admin_view(self.upload_image),
                 name="posts_post_upload_image"),
            path("preview/", self.admin_site.admin_view(self.preview),
                 name="posts_post_preview"),
        ]
        return extra + super().get_urls()

    def _check_can_edit(self, request):
        if not (self.has_add_permission(request) or self.has_change_permission(request)):
            raise PermissionDenied

    @staticmethod
    def _error(code, status):
        # Error codes understood by EasyMDE's upload feature.
        return JsonResponse({"error": code}, status=status)

    def upload_image(self, request):
        """Save an image dropped into the editor; reply in EasyMDE's JSON format."""
        if request.method != "POST":
            return self._error("importError", 405)
        self._check_can_edit(request)
        upload = request.FILES.get("image")
        if upload is None:
            return self._error("noFileGiven", 400)
        if upload.size > MAX_UPLOAD_BYTES:
            return self._error("fileTooLarge", 413)
        try:
            # Opens the file with Pillow, so non-images are rejected.
            image = forms.ImageField().clean(upload)
        except ValidationError:
            return self._error("typeNotAllowed", 415)
        ext = UPLOAD_FORMATS.get(image.image.format)
        if ext is None:
            return self._error("typeNotAllowed", 415)
        image.seek(0)
        name = default_storage.save(f"post_images/uploads/{uuid.uuid4().hex}.{ext}", image)
        return JsonResponse({"data": {"filePath": default_storage.url(name)}})

    def preview(self, request):
        """Render editor content exactly as the live post page would."""
        if request.method != "POST":
            return self._error("importError", 405)
        self._check_can_edit(request)
        images, title = (), ""
        post_id = request.POST.get("post_id", "")
        if post_id.isdigit():
            post = Post.objects.filter(pk=int(post_id)).first()
            if post:
                images, title = post.images.all(), post.title
        html = render_markdown(request.POST.get("content", ""), images, fallback_alt=title)
        return JsonResponse({"html": html})

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["name"]
