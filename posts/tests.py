import importlib
import io
import shutil
import tempfile

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Post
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
            markdown_to_text('## Title\n\n![x](/m/a.png "Caption")\n\n- **one** & two'),
            "Title one & two",
        )


class FigureTests(TestCase):
    def test_image_on_own_line_becomes_figure_with_caption(self):
        html = render_markdown('Intro\n\n![A cat](/media/post_images/c.png "My <b>cat</b>")\n\nEnd')
        self.assertInHTML(
            '<figure class="image"><img src="/media/post_images/c.png" alt="A cat">'
            "<figcaption>My &lt;b&gt;cat&lt;/b&gt;</figcaption></figure>",
            html,
        )
        self.assertIn("<p>Intro</p>", html)

    def test_caption_used_as_alt_when_alt_is_empty(self):
        html = render_markdown('![](/m/c.png "Caption")')
        self.assertInHTML('<img src="/m/c.png" alt="Caption">', html)

    def test_image_without_caption(self):
        html = render_markdown("![A cat](/m/c.png)")
        self.assertInHTML('<figure class="image"><img src="/m/c.png" alt="A cat"></figure>', html)

    def test_image_inside_text_stays_inline(self):
        html = render_markdown("Look ![x](/m/c.png) here")
        self.assertNotIn("<figure", html)

    def test_windows_line_endings(self):
        html = render_markdown('Intro\r\n\r\n![x](/m/c.png "Cap")\r\n\r\nEnd')
        self.assertIn("<figcaption>Cap</figcaption>", html)


class PostModelTests(TestCase):
    def test_excerpt_and_read_time_ignore_markup(self):
        post = Post.objects.create(title="T", content="## Hello\n\n**Big** news")
        self.assertEqual(post.excerpt, "Hello Big news")
        self.assertEqual(post.estimated_read_time, 1)


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AdminEditorTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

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
        self.assertRegex(response.json()["data"]["filePath"], r"^/media/post_images/\w+\.png$")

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

class CoverImageTests(TestCase):
    def test_first_image_in_content(self):
        post = Post.objects.create(
            title="T", content="Hi\n\n![a](/media/post_images/a.png?v=1&s=2)\n\n![b](/media/post_images/b.png)",
        )
        self.assertEqual(post.cover_image_url(), "/media/post_images/a.png?v=1&s=2")

    def test_no_image(self):
        post = Post.objects.create(title="T", content="Just text")
        self.assertEqual(post.cover_image_url(), "")

    def test_featured_post_on_home_page(self):
        # The home page features the post with this title.
        Post.objects.create(
            title="Deploying Django application on AWS", published=True,
            content="Intro\n\n![dropped](/media/post_images/a.png)",
        )
        response = self.client.get("/")
        self.assertContains(response, '<img src="/media/post_images/a.png" alt="">', html=True)

    def test_featured_post_without_image_has_no_broken_img(self):
        Post.objects.create(title="Deploying Django application on AWS", published=True, content="Text")
        response = self.client.get("/")
        self.assertNotContains(response, '<img src=""')


class RemoveImageMarkersMigrationTests(TestCase):
    def test_marker_lines_are_removed(self):
        migration = importlib.import_module("posts.migrations.0008_remove_imagepost")
        post = Post.objects.create(
            title="T", content="Intro\r\n\r\n[[image 1]]\r\n\r\nSee [[image 2]] inline\r\n[[image 3]]",
        )
        migration.remove_image_markers(django_apps, None)
        post.refresh_from_db()
        self.assertEqual(post.content, "Intro\r\n\r\n\r\nSee [[image 2]] inline\r\n")
