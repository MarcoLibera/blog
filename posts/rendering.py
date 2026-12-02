"""Turn a post's Markdown content into safe HTML (and plain text).

Post content is Markdown. On top of standard Markdown, a line containing
only ``[[image N]]`` inserts the post's Nth attached image (counting from 1)
as a figure with its caption.
"""
import html as html_lib
import re

import markdown
import nh3
from django.utils.html import format_html, strip_tags
from django.utils.safestring import mark_safe

IMAGE_MARKER = re.compile(r"^[ \t]*\[\[image (\d+)\]\][ \t]*$", re.MULTILINE)

MARKDOWN_EXTENSIONS = [
    "extra",       # tables, fenced code blocks, footnotes, ...
    "nl2br",       # a single line break inside a paragraph stays a line break
    "sane_lists",
]

# nh3's defaults cover everything Markdown produces; also keep the class on
# image figures (for the site's CSS) and on code blocks (language hints).
ALLOWED_ATTRIBUTES = {
    **nh3.ALLOWED_ATTRIBUTES,
    "figure": {"class"},
    "code": {"class"},
}


def _figure_html(image, fallback_alt):
    caption = format_html("<figcaption>{}</figcaption>", image.caption) if image.caption else ""
    return format_html(
        '<figure class="image"><img src="{}" alt="{}">{}</figure>',
        image.image.url, image.caption or fallback_alt, caption,
    )


def _normalize(content):
    # Text submitted from browser forms uses \r\n line endings.
    return (content or "").replace("\r\n", "\n").replace("\r", "\n")


def render_markdown(content, images=(), fallback_alt=""):
    """Render Markdown ``content`` to sanitized HTML, expanding [[image N]] markers."""
    images = list(images)

    def replace_marker(match):
        n = int(match.group(1)) - 1
        if 0 <= n < len(images):
            # Blank lines around it make Markdown treat it as a raw HTML block.
            return f"\n\n{_figure_html(images[n], fallback_alt)}\n\n"
        return ""

    text = IMAGE_MARKER.sub(replace_marker, _normalize(content))
    html = markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS)
    return mark_safe(nh3.clean(html, attributes=ALLOWED_ATTRIBUTES))


def render_post_html(post):
    return render_markdown(post.content, post.images.all(), fallback_alt=post.title)


def markdown_to_text(content):
    """Plain text of Markdown ``content`` (for excerpts and word counts)."""
    text = IMAGE_MARKER.sub("", _normalize(content))
    html = markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS)
    text = html_lib.unescape(strip_tags(html.replace("<br />", " ")))
    return " ".join(text.split())
