import uuid

from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.http import JsonResponse
from django.urls import path, reverse

from .models import Post, Tag
from .rendering import render_markdown
from .widgets import MarkdownEditorWidget

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
UPLOAD_FORMATS = {"JPEG": "jpg", "PNG": "png", "GIF": "gif", "WEBP": "webp"}


# Register your models here.
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    autocomplete_fields = ("tags",)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "content" in form.base_fields:
            form.base_fields["content"].widget = MarkdownEditorWidget(
                upload_url=reverse("admin:posts_post_upload_image"),
                preview_url=reverse("admin:posts_post_preview"),
            )
            form.base_fields["content"].help_text = (
                "Markdown. Drag images in, paste them, or use the image button. "
                'An image on its own line is shown as a figure; add a caption as '
                '![description](url "Caption").'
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
        name = default_storage.save(f"post_images/{uuid.uuid4().hex}.{ext}", image)
        return JsonResponse({"data": {"filePath": default_storage.url(name)}})

    def preview(self, request):
        """Render editor content exactly as the live post page would."""
        if request.method != "POST":
            return self._error("importError", 405)
        self._check_can_edit(request)
        html = render_markdown(request.POST.get("content", ""))
        return JsonResponse({"html": html})

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["name"]
