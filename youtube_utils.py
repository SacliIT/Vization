import re
from urllib.parse import urlparse, parse_qs
import requests

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
    CouldNotRetrieveTranscript,
)

VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")

YOUTUBE_HOSTS = ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com")


def extract_video_id(url):
    if not url:
        return None

    url = url.strip()
    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    video_id = None

    if host == "youtu.be":
        video_id = parsed.path.lstrip("/").split("/")[0]
    elif host in YOUTUBE_HOSTS:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        elif parsed.path.startswith(("/embed/", "/shorts/", "/live/")):
            video_id = parsed.path.split("/")[2]

    if video_id and VIDEO_ID_PATTERN.match(video_id):
        return video_id

    return None

def get_video_info(video_id):
    watch_url = f"https://www.youtube.com/watch?v={video_id}"

    try:
        response = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": watch_url, "format": "json"},
            timeout=10,
        )
    except requests.RequestException:
        return None

    if response.status_code != 200:
        return None

    data = response.json()

    return {
        "video_id": video_id,
        "url": watch_url,
        "title": data.get("title", "Untitled video"),
        "channel": data.get("author_name", "Unknown channel"),
        "thumbnail": f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg",
    }

def get_transcript(video_id):
    api = YouTubeTranscriptApi()

    try:
        fetched = api.fetch(video_id, languages=["en"])
        text = " ".join(snippet.text for snippet in fetched)
    except TranscriptsDisabled:
        return None, "Captions are disabled for this video."
    except NoTranscriptFound:
        return None, "No English transcript was found for this video."
    except VideoUnavailable:
        return None, "This video is unavailable."
    except CouldNotRetrieveTranscript:
        return None, "Could not retrieve the transcript. Please try again later."

    if not text.strip():
        return None, "The transcript is empty."

    return text, None

if __name__ == "__main__":
    video_id = extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    transcript, error = get_transcript(video_id)
    if error:
        print("ERROR:", error)
    else:
        print("Transcript length:", len(transcript), "characters")
        print("First 200 characters:")
        print(transcript[:200])

    # Pekeng video ID, para makita ang error
    transcript, error = get_transcript("AAAAAAAAAAA")
    print("Fake video ->", transcript, "|", error)