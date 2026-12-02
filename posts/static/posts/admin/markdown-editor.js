/* Turns the post content textarea in the admin into an EasyMDE Markdown editor. */
(function () {
  "use strict";

  function csrfToken(textarea) {
    var form = textarea.closest("form");
    var input = form && form.querySelector("input[name=csrfmiddlewaretoken]");
    return input ? input.value : "";
  }

  function setUp(textarea) {
    var token = csrfToken(textarea);
    var previewUrl = textarea.dataset.previewUrl;
    var postId = textarea.dataset.postId || "";
    var lastHtml = "";
    var timer = null;

    // The editor hides the textarea, so the browser can't focus it to show a
    // "required" message; Django still validates the field on save.
    textarea.removeAttribute("required");

    // Preview uses the site's own renderer, so it matches the published page.
    function previewRender(plainText, preview) {
      clearTimeout(timer);
      timer = setTimeout(function () {
        var body = new FormData();
        body.append("content", plainText);
        body.append("post_id", postId);
        body.append("csrfmiddlewaretoken", token);
        fetch(previewUrl, { method: "POST", body: body, credentials: "same-origin" })
          .then(function (r) {
            if (!r.ok) throw new Error("HTTP " + r.status);
            return r.json();
          })
          .then(function (data) {
            lastHtml = data.html;
            preview.innerHTML = lastHtml;
          })
          .catch(function (err) {
            preview.innerHTML = "<p><em>Preview unavailable (" + err.message + ").</em></p>";
          });
      }, 250);
      return lastHtml || "<p><em>Rendering preview…</em></p>";
    }

    new EasyMDE({
      element: textarea,
      forceSync: true,
      spellChecker: false,
      autoDownloadFontAwesome: true,
      minHeight: "420px",
      sideBySideFullscreen: false,
      previewRender: previewRender,
      uploadImage: true,
      imageUploadEndpoint: textarea.dataset.uploadUrl,
      imagePathAbsolute: true,
      imageCSRFToken: token,
      imageMaxSize: 5 * 1024 * 1024,
      imageAccept: "image/png, image/jpeg, image/gif, image/webp",
      toolbar: [
        "bold", "italic", "strikethrough", "|",
        "heading-2", "heading-3", "|",
        "quote", "unordered-list", "ordered-list", "|",
        "link", "upload-image", "code", "table", "horizontal-rule", "|",
        "preview", "side-by-side", "fullscreen", "|",
        "undo", "redo", "guide",
      ],
      status: ["upload-image", "words", "lines"],
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("textarea[data-markdown-editor]").forEach(setUp);
  });
})();
