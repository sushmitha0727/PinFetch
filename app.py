
from flask import Flask, render_template, request, jsonify
from urllib.parse import urlparse

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/inspect", methods=["POST"])
def inspect_link():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()

    if not url:
        return jsonify({
            "success": False,
            "message": "Please paste a Pinterest link."
        }), 400

    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()

        valid_domain = (
            host == "pinterest.com"
            or host.endswith(".pinterest.com")
            or host == "pin.it"
        )

        if parsed.scheme not in ("http", "https") or not valid_domain:
            return jsonify({
                "success": False,
                "message": "Please enter a valid Pinterest link."
            }), 400

        return jsonify({
            "success": True,
            "message": "Pinterest link accepted! Media retrieval needs an authorized source.",
            "url": url
        })

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Invalid URL. Please try again."
        }), 400


if __name__ == "__main__":
    app.run(debug=True)
