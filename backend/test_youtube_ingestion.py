import os
import unittest
import sys
from types import ModuleType
from unittest.mock import patch

from app.services.ingestion.chunker import chunk_transcript
from app.services.ingestion.youtube_transcript import parse_video_id, _transcript_client


class YouTubeIngestionTests(unittest.TestCase):
    def test_parse_supported_video_urls(self):
        video_id = "dQw4w9WgXcQ"
        self.assertEqual(parse_video_id(f"https://youtu.be/{video_id}"), video_id)
        self.assertEqual(
            parse_video_id(f"https://www.youtube.com/watch?v={video_id}&t=20"),
            video_id,
        )
        self.assertEqual(
            parse_video_id(f"https://youtube.com/shorts/{video_id}"), video_id
        )

    def test_reject_non_youtube_or_invalid_video_urls(self):
        for url in ("https://example.com/watch?v=dQw4w9WgXcQ", "not a URL"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_video_id(url)

    def test_chunks_retain_transcript_time_ranges(self):
        chunks = chunk_transcript([
            {"text": "First caption", "start": 12.5, "duration": 2.0},
            {"text": "Second caption", "start": 15.0, "duration": 3.0},
        ])
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0]["start_time"], 12.5)
        self.assertEqual(chunks[0]["end_time"], 18.0)
        self.assertIn("First caption Second caption", chunks[0]["text"])

    def test_client_uses_configured_webshare_proxy_credentials(self):
        package = ModuleType("youtube_transcript_api")
        proxies = ModuleType("youtube_transcript_api.proxies")

        class FakeProxyConfig:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        class FakeApi:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        package.YouTubeTranscriptApi = FakeApi
        proxies.WebshareProxyConfig = FakeProxyConfig
        with patch.dict(sys.modules, {
            "youtube_transcript_api": package,
            "youtube_transcript_api.proxies": proxies,
        }), patch.dict(os.environ, {
            "YOUTUBE_PROXY_USERNAME": "proxy-user",
            "YOUTUBE_PROXY_PASSWORD": "proxy-pass",
        }, clear=True):
            client = _transcript_client()

        proxy = client.kwargs["proxy_config"]
        self.assertEqual(proxy.kwargs, {
            "proxy_username": "proxy-user",
            "proxy_password": "proxy-pass",
        })


if __name__ == "__main__":
    unittest.main()
