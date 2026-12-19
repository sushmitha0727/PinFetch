function showResults(result, container) {
    container.innerHTML = "";

    const card = document.createElement("div");
    card.className = "result-card";

    if (result.image && result.image.preview) {
        const img = document.createElement("img");
        img.src = result.image.preview;
        img.alt = result.title || "Pinterest media";
        card.appendChild(img);
    }

    const title = document.createElement("h3");
    title.textContent = result.title || "Pinterest media";
    card.appendChild(title);

    const actions = document.createElement("div");
    actions.className = "result-actions";

    if (result.image && result.image.download) {
        const btn = document.createElement("a");
        btn.className = "download-btn";
        btn.href = "/api/download?src=" + encodeURIComponent(result.image.download);
        btn.textContent = "Download Image";
        actions.appendChild(btn);
    }

    if (result.video && result.video.download) {
        const btn = document.createElement("a");
        btn.className = "download-btn";
        btn.href = "/api/download?src=" + encodeURIComponent(result.video.download);
        btn.textContent = "Download Video";
        actions.appendChild(btn);
    }

    card.appendChild(actions);
    container.appendChild(card);
}


async function findMedia() {

    const input = document.getElementById("pinUrl");
    const message = document.getElementById("message");

    // create the results area once, right below the message
    let results = document.getElementById("results");
    if (!results) {
        results = document.createElement("div");
        results.id = "results";
        message.insertAdjacentElement("afterend", results);
    }
    results.innerHTML = "";

    const url = input.value.trim();

    if (!url) {
        message.textContent = "Please paste a Pinterest link!";
        return;
    }

    message.textContent = "Checking your link...";

    try {

        const response = await fetch("/api/inspect", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ url: url })
        });

        const result = await response.json();

        if (!response.ok) {
            message.textContent = result.message;
            return;
        }

        message.textContent = result.message;
        showResults(result, results);

    } catch (error) {

        message.textContent =
            "Something went wrong. Please try again.";

    }
}


async function pasteLink() {

    const input = document.getElementById("pinUrl");
    const message = document.getElementById("message");

    try {

        input.value = await navigator.clipboard.readText();

        message.textContent = "Link pasted successfully!";

    } catch (error) {

        message.textContent =
            "Please paste your link using Ctrl + V.";

        input.focus();
    }
}


function toggleMenu() {

    document.querySelector(".nav-links").classList.toggle("show");

}