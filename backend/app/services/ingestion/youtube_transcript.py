"""YouTube URL validation, public metadata, and caption extraction."""

import json
import os
import re
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen



VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")


class TranscriptAccessBlockedError(Exception):
    """The host network is blocked from retrieving YouTube captions."""


def _transcript_client():
    from youtube_transcript_api import YouTubeTranscriptApi

    proxy_url = os.getenv("YOUTUBE_PROXY_URL", "").strip()
    proxy_username = os.getenv("YOUTUBE_PROXY_USERNAME", "").strip()
    proxy_password = os.getenv("YOUTUBE_PROXY_PASSWORD", "").strip()

    if proxy_url:
        from youtube_transcript_api.proxies import GenericProxyConfig

        return YouTubeTranscriptApi(
            proxy_config=GenericProxyConfig(http_url=proxy_url, https_url=proxy_url)
        )
    if proxy_username or proxy_password:
        if not proxy_username or not proxy_password:
            raise ValueError(
                "Both YOUTUBE_PROXY_USERNAME and YOUTUBE_PROXY_PASSWORD are required."
            )
        from youtube_transcript_api.proxies import WebshareProxyConfig

        return YouTubeTranscriptApi(
            proxy_config=WebshareProxyConfig(
                proxy_username=proxy_username,
                proxy_password=proxy_password,
            )
        )
    return YouTubeTranscriptApi()


def parse_video_id(url: str) -> str:
    try:
        parsed = urlparse(url.strip())
    except ValueError as error:
        raise ValueError("Enter a valid YouTube video URL.") from error

    host = (parsed.hostname or "").lower().removeprefix("www.")
    video_id = ""
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Enter a valid YouTube video URL.")
    if host in {"youtube.com", "m.youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith(("/embed/", "/shorts/", "/live/")):
            video_id = parsed.path.split("/")[2]
    elif host == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]

    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise ValueError("Enter a valid YouTube video URL.")
    return video_id


def _video_title(video_id: str) -> str:
    request = Request(
        f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json",
        headers={"User-Agent": "MindKoto/1.0"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            return json.loads(response.read().decode("utf-8")).get("title", "YouTube video")
    except (URLError, TimeoutError, ValueError, KeyError):
        return "YouTube video"


def extract_youtube_transcript(url: str) -> dict:
    video_id = parse_video_id(url)
    title = _video_title(video_id)
    api = _transcript_client()

    try:
        transcripts = api.list(video_id)
        available = list(transcripts)
        if not available:
            raise ValueError("This video has no available captions or transcript.")
        # Prefer English/Hindi captions when available, then use any published
        # transcript so videos in other languages remain supported.
        transcript = next(
            (item for code in ("en", "hi") for item in available
             if item.language_code == code),
            available[0],
        )
        fetched = transcript.fetch()
        segments = [
            {"text": item.text, "start": item.start, "duration": item.duration}
            for item in fetched
        ]
    except ValueError:
        raise
    except Exception as error:
        if type(error).__name__ in {"RequestBlocked", "IpBlocked", "RetryError"}:
            raise TranscriptAccessBlockedError(
                "YouTube is blocking transcript requests from this server. "
                "A rotating residential proxy must be configured in the backend Vercel environment."
            ) from error
        # Avoid exposing implementation details or upstream response data.
        raise ValueError(
            "Captions are unavailable for this video. Check that captions are enabled and the video is publicly accessible."
        ) from error

    if not segments:
        raise ValueError("This video has no usable transcript captions.")
    return {
        "video_id": video_id,
        "title": title,
        "language_code": transcript.language_code,
        "segments": segments,
    }
