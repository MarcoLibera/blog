"""Turn a post's Markdown content into safe HTML (and plain text).

Post content is Markdown. An image on a line of its own becomes a figure,
and its title becomes the caption:

    ![Description of the image](/media/post_images/photo.jpg "Caption")
"""
import html as html_lib
import re
import xml.etree.ElementTree as etree

import markdown
import nh3
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor


class _FigureTreeprocessor(Treeprocessor):
    """Turn a paragraph holding only an image into <figure> with a caption."""

    def run(self, root):
        for p in list(root.iter("p")):
            children = list(p)
            if (
                len(children) != 1
                or children[0].tag != "img"
                or (p.text or "").strip()
                or (children[0].tail or "").strip()
            ):
                continue
            img = children[0]
            caption = img.attrib.pop("title", "").strip()
            if caption and not img.get("alt"):
                img.set("alt", caption)
            p.tag = "figure"
            p.set("class", "image")
            p.text = img.tail = None
            if caption:
                etree.SubElement(p, "figcaption").text = caption


class _FigureExtension(Extension):
    def extendMarkdown(self, md):
        # Runs after inline parsing (priority 20), when <img> elements exist.
        md.treeprocessors.register(_FigureTreeprocessor(md), "figures", 5)


MARKDOWN_EXTENSIONS = [
    "extra",       # tables, fenced code blocks, footnotes, ...
    "nl2br",       # a single line break inside a paragraph stays a line break
    "sane_lists",
    _FigureExtension(),
]

# nh3's defaults cover everything Markdown produces; also keep the class on
# image figures (for the site's CSS) and on code blocks (language hints).
ALLOWED_ATTRIBUTES = {
    **nh3.ALLOWED_ATTRIBUTES,
    "figure": {"class"},
    "code": {"class"},
}

IMG_SRC = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')


def _normalize(content):
    # Text submitted from browser forms uses \r\n line endings.
    return (content or "").replace("\r\n", "\n").replace("\r", "\n")


def render_markdown(content):
    """Render Markdown ``content`` to sanitized HTML."""
    html = markdown.markdown(_normalize(content), extensions=MARKDOWN_EXTENSIONS)
    return mark_safe(nh3.clean(html, attributes=ALLOWED_ATTRIBUTES))


def first_image_url(content):
    """URL of the first image in Markdown ``content``, or ""."""
    match = IMG_SRC.search(render_markdown(content))
    return html_lib.unescape(match.group(1)) if match else ""


def markdown_to_text(content):
    """Plain text of Markdown ``content`` (for excerpts and word counts)."""
    html = render_markdown(content).replace("<br>", " ")
    # Captions aren't part of the running text.
    html = re.sub(r"<figcaption>.*?</figcaption>", " ", html, flags=re.S)
    text = html_lib.unescape(strip_tags(html))
    return " ".join(text.split())
