
async function findMedia() {

    const input = document.getElementById("pinUrl");
    const message = document.getElementById("message");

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
