from django import template

from posts.rendering import render_markdown

register = template.Library()


@register.simple_tag
def render_post(post):
    return render_markdown(post.content)
