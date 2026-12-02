document.addEventListener("DOMContentLoaded", function () {
    var form = document.getElementById("summarize-form");
    var button = document.getElementById("summarize-btn");

    if (!form || !button) {
        return;
    }

    form.addEventListener("submit", function () {
        button.disabled = true;
        button.innerHTML =
            '<span class="spinner-border spinner-border-sm me-2"></span>Summarizing...';
    });
});

window.addEventListener("pageshow", function (event) {
    if (event.persisted) {
        var button = document.getElementById("summarize-btn");
        if (button) {
            button.disabled = false;
            button.textContent = "Summarize";
        }
    }
});