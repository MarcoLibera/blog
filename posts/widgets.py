from django import forms

EASYMDE = "posts/vendor/easymde-2.21.0"


class MarkdownEditorWidget(forms.Textarea):
    """A textarea that the admin turns into an EasyMDE Markdown editor.

    ``upload_url`` receives dropped/pasted images; ``preview_url`` renders the
    preview with the same code as the live site.
    """

    def __init__(self, upload_url, preview_url, attrs=None):
        attrs = {
            "data-markdown-editor": "",
            "data-upload-url": upload_url,
            "data-preview-url": preview_url,
            **(attrs or {}),
        }
        super().__init__(attrs=attrs)

    class Media:
        css = {
            "all": (
                f"{EASYMDE}/easymde.min.css",
                "posts/admin/markdown-editor.css",
            )
        }
        js = (
            f"{EASYMDE}/easymde.min.js",
            "posts/admin/markdown-editor.js",
        )
