import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    stream_with_context,
    redirect,
)

app = Flask(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def is_pinterest_host(host):
    return host == "pinterest.com" or host.endswith(".pinterest.com") or host == "pin.it"


def is_pinimg_host(host):
    return host == "pinimg.com" or host.endswith(".pinimg.com")


def find_video_url(html):
    """Search the pin page's embedded data for a playable MP4 link."""
    text = html.replace("\\/", "/").replace("\\u002F", "/")

    # 1) direct mp4 links on Pinterest's CDN
    mp4s = re.findall(r'https://[^"\'\s\\<>]+?\.mp4', text)
    mp4s = [u for u in mp4s if is_pinimg_host((urlparse(u).hostname or "").lower())]
    if mp4s:
        best = [u for u in mp4s if "720p" in u]
        return (best or mp4s)[0]

    # 2) HLS (.m3u8) links: Pinterest hosts a matching mp4 at the /720p/ path
    m3u8s = re.findall(r'https://[^"\'\s\\<>]+?\.m3u8', text)
    m3u8s = [u for u in m3u8s if is_pinimg_host((urlparse(u).hostname or "").lower())]
    if m3u8s:
        return m3u8s[0].replace("/hls/", "/720p/").replace(".m3u8", ".mp4")

    return None


def fetch_media(url):
    """Read the public pin page and work out whether it's a photo or a video."""
    resp = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
    resp.raise_for_status()

    final_host = (urlparse(resp.url).hostname or "").lower()
    if not is_pinterest_host(final_host):
        raise ValueError("Link does not lead to Pinterest.")

    soup = BeautifulSoup(resp.text, "html.parser")

    def meta(prop):
        tag = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
        return tag["content"] if tag and tag.get("content") else None

    title = meta("og:title") or "Pinterest media"
    image = meta("og:image")
    og_type = (meta("og:type") or "").lower()
    video_url = find_video_url(resp.text)

    is_video = bool(video_url) or "video" in og_type or '"video_list"' in resp.text

    media = {"title": title, "type": "image", "image": None, "video": None}
    preview_ok = image and is_pinimg_host((urlparse(image).hostname or "").lower())

    if is_video:
        media["type"] = "video"
        if preview_ok:
            media["image"] = {"preview": image}  # thumbnail only, NOT downloadable
        if video_url:
            media["video"] = {"download": video_url}
    elif preview_ok:
        original = re.sub(r"/\d+x(?:\d+)?/", "/originals/", image, count=1)
        media["image"] = {"preview": image, "download": original}

    return media


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/inspect", methods=["POST"])
def inspect_link():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()

    if not url:
        return jsonify({"success": False, "message": "Please paste a Pinterest link."}), 400

    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()

        if parsed.scheme not in ("http", "https") or not is_pinterest_host(host):
            return jsonify({"success": False, "message": "Please enter a valid Pinterest link."}), 400
    except ValueError:
        return jsonify({"success": False, "message": "Invalid URL. Please try again."}), 400

    try:
        media = fetch_media(url)
    except requests.RequestException:
        return jsonify({
            "success": False,
            "message": "Couldn't reach that pin. It may be private, removed, or blocked."
        }), 502
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400

    # only succeed if there is a real file to download
    # (a video pin's thumbnail alone does not count)
    has_download = (
        (media["image"] and media["image"].get("download"))
        or (media["video"] and media["video"].get("download"))
    )
    if not has_download:
        msg = (
            "This is a video pin, but the video file couldn't be extracted."
            if media["type"] == "video"
            else "No downloadable media was found for this pin."
        )
        return jsonify({"success": False, "message": msg}), 404

    return jsonify({"success": True, "message": "Media found!", **media})


@app.route("/api/download")
def download():
    src = request.args.get("src", "")
    parsed = urlparse(src)
    host = (parsed.hostname or "").lower()

    # only ever handle Pinterest's image/video CDN, never arbitrary sites
    if parsed.scheme not in ("http", "https") or not is_pinimg_host(host):
        return jsonify({"success": False, "message": "Invalid media source."}), 400

    dl_headers = {**HEADERS, "Referer": "https://www.pinterest.com/"}

    # try the original first, then a smaller version of the same image
    candidates = [src]
    if "/originals/" in src:
        candidates.append(src.replace("/originals/", "/736x/"))

    upstream = None
    for candidate in candidates:
        try:
            r = requests.get(candidate, headers=dl_headers, stream=True, timeout=15)
            if r.status_code == 200:
                upstream = r
                break
            print(f"[download] {candidate} -> HTTP {r.status_code}", flush=True)
        except requests.RequestException as e:
            print(f"[download] {candidate} -> {e}", flush=True)

    # server was blocked: let the user's own browser fetch the file instead
    if upstream is None:
        return redirect(src, code=302)

    content_type = upstream.headers.get("Content-Type", "application/octet-stream")
    ext = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
        "video/mp4": "mp4",
    }.get(content_type.split(";")[0], "bin")

    return Response(
        stream_with_context(upstream.iter_content(chunk_size=8192)),
        content_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="pinfetch.{ext}"'},
    )


if __name__ == "__main__":
    app.run()