"""Remove the separate post image table.

Images now live in the post text as Markdown. Lines that only held an old
``[[image N]]`` marker are deleted so they don't show up as literal text.
Uploaded image files are left on disk.
"""
import re

from django.db import migrations

MARKER_LINE = re.compile(r"^[ \t]*\[\[image \d+\]\][ \t]*(?:\r?\n|\Z)", re.MULTILINE)


def remove_image_markers(apps, schema_editor):
    Post = apps.get_model("posts", "Post")
    for post in Post.objects.filter(content__contains="[[image "):
        new_content = MARKER_LINE.sub("", post.content)
        if new_content != post.content:
            # update() skips save(), so last_updated and excerpts are untouched.
            Post.objects.filter(pk=post.pk).update(content=new_content)


class Migration(migrations.Migration):

    dependencies = [
        ('posts', '0007_tag_rename_date_post_date_created_post_tags'),
    ]

    operations = [
        migrations.RunPython(remove_image_markers, migrations.RunPython.noop),
        migrations.DeleteModel(
            name='ImagePost',
        ),
    ]
