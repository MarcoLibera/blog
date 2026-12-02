import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import ImagePost, Post
from .rendering import markdown_to_text, render_markdown

MEDIA_ROOT = tempfile.mkdtemp()


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, "PNG")
    return buf.getvalue()


class RenderMarkdownTests(TestCase):
    def test_markdown_features(self):
        html = render_markdown("## Heading\n\n- one\n- two\n\n1. first\n\n**bold** and *it*")
        self.assertIn("<h2>Heading</h2>", html)
        self.assertIn("<ul>\n<li>one</li>", html)
        self.assertIn("<ol>", html)
        self.assertIn("<strong>bold</strong>", html)

    def test_plain_text_posts_render_like_before(self):
        html = render_markdown("First line\nsecond line\n\nNew paragraph")
        self.assertIn("<p>First line<br>\nsecond line</p>", html)
        self.assertIn("<p>New paragraph</p>", html)

    def test_unsafe_html_is_removed(self):
        html = render_markdown('Hi <script>alert(1)</script> <a href="javascript:x" onclick="y">l</a>')
        self.assertNotIn("<script", html)
        self.assertNotIn("javascript:", html)
        self.assertNotIn("onclick", html)

    def test_markdown_image(self):
        html = render_markdown("![A cat](/media/cat.png)")
        self.assertInHTML('<img src="/media/cat.png" alt="A cat">', html)

    def test_text_for_excerpts(self):
        self.assertEqual(
            markdown_to_text("## Title\n\n[[image 1]]\n\n- **one** & two"),
            "Title one & two",
        )


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ImageMarkerTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def test_image_marker_becomes_figure(self):
        post = Post.objects.create(title="T", content="Intro\n\n[[image 1]]\n\n[[image 9]]\n\nEnd")
        ImagePost.objects.create(
            post=post, caption="A <b>caption</b>",
            image=SimpleUploadedFile("x.png", png_bytes(), content_type="image/png"),
        )
        html = render_markdown(post.content, post.images.all(), fallback_alt=post.title)
        self.assertIn('<figure class="image"><img src="/media/post_images/', html)
        self.assertIn("<figcaption>A &lt;b&gt;caption&lt;/b&gt;</figcaption>", html)
        self.assertNotIn("[[image", html)
        self.assertEqual(html.count("<figure"), 1)  # image 9 doesn't exist

    def test_image_marker_with_windows_line_endings(self):
        post = Post.objects.create(title="T", content="Intro\r\n\r\n[[image 1]]\r\n\r\nEnd")
        ImagePost.objects.create(
            post=post, image=SimpleUploadedFile("x.png", png_bytes(), content_type="image/png"),
        )
        html = render_markdown(post.content, post.images.all(), fallback_alt=post.title)
        self.assertIn('<figure class="image">', html)
        self.assertNotIn("[[image", html)

    def test_excerpt_and_read_time_ignore_markup(self):
        post = Post.objects.create(title="T", content="## Hello\n\n**Big** news")
        self.assertEqual(post.excerpt, "Hello Big news")
        self.assertEqual(post.estimated_read_time, 1)


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AdminEditorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser("admin", "a@example.com", "pw")

    def setUp(self):
        self.client.force_login(self.admin)

    def test_add_page_uses_markdown_editor(self):
        response = self.client.get(reverse("admin:posts_post_add"))
        self.assertContains(response, "data-markdown-editor")
        self.assertContains(response, "easymde.min.js")

    def test_upload_image(self):
        upload = SimpleUploadedFile("photo.png", png_bytes(), content_type="image/png")
        response = self.client.post(reverse("admin:posts_post_upload_image"), {"image": upload})
        self.assertEqual(response.status_code, 200)
        self.assertRegex(response.json()["data"]["filePath"], r"^/media/post_images/uploads/\w+\.png$")

    def test_upload_rejects_non_images(self):
        upload = SimpleUploadedFile("evil.png", b"<script>", content_type="image/png")
        response = self.client.post(reverse("admin:posts_post_upload_image"), {"image": upload})
        self.assertEqual(response.status_code, 415)
        self.assertEqual(response.json(), {"error": "typeNotAllowed"})

    def test_upload_without_file(self):
        response = self.client.post(reverse("admin:posts_post_upload_image"))
        self.assertEqual(response.status_code, 400)

    def test_preview(self):
        response = self.client.post(reverse("admin:posts_post_preview"), {"content": "# Hi"})
        self.assertEqual(response.json(), {"html": "<h1>Hi</h1>"})

    def test_endpoints_require_staff_login(self):
        self.client.logout()
        for name in ("admin:posts_post_upload_image", "admin:posts_post_preview"):
            response = self.client.post(reverse(name))
            self.assertEqual(response.status_code, 302)  # redirected to admin login
