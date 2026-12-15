"""YouTube URL validation, public metadata, and caption extraction."""

import json
import re
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen



VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")


class TranscriptAccessBlockedError(Exception):
    """The host network is blocked from retrieving YouTube captions."""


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


def video_metadata(url: str) -> dict:
    video_id = parse_video_id(url)
    return {"video_id": video_id, "title": _video_title(video_id)}


def extract_youtube_transcript(url: str) -> dict:
    from youtube_transcript_api import YouTubeTranscriptApi

    metadata = video_metadata(url)
    video_id = metadata["video_id"]
    title = metadata["title"]
    api = YouTubeTranscriptApi()

    try:
        transcripts = api.list(video_id)
        available = list(transcripts)
        if not available:
            raise TranscriptAccessBlockedError(
                "Vercel could not read this video's caption list. This does not confirm the captions are disabled; YouTube may be restricting transcript requests from cloud servers."
            )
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
    except Exception as error:
        error_name = type(error).__name__
        if error_name in {"TranscriptsDisabled", "NoTranscriptFound"}:
            raise ValueError(
                "YouTube reports that this video has no available captions."
            ) from error
        if error_name in {
            "RequestBlocked",
            "IpBlocked",
            "RetryError",
            "YouTubeRequestFailed",
        }:
            raise TranscriptAccessBlockedError(
                "Vercel could not retrieve this video's transcript. The video may be public and have captions; YouTube can still block requests from cloud servers."
            ) from error
        # Avoid exposing implementation details or upstream response data.
        raise TranscriptAccessBlockedError(
            "Vercel could not retrieve this video's transcript. This does not confirm that captions are disabled; YouTube may be restricting cloud-server requests."
        ) from error

    if not segments:
        raise ValueError("This video has no usable transcript captions.")
    return {
        "video_id": video_id,
        "title": title,
        "language_code": transcript.language_code,
        "segments": segments,
    }
