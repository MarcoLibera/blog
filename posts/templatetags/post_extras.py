from django import template

from posts.rendering import render_post_html

register = template.Library()


@register.simple_tag
def render_post(post):
    return render_post_html(post)
