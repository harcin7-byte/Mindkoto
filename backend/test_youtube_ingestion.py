import unittest

from app.services.ingestion.chunker import chunk_transcript, chunk_transcript_text
from app.services.ingestion.youtube_transcript import parse_video_id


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

    def test_user_provided_transcript_uses_shared_chunk_format(self):
        chunks = chunk_transcript_text("Machine learning. " * 100, chunk_size=80, overlap=10)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0]["chunk_id"], 1)
        self.assertEqual(chunks[1]["chunk_index"], 1)
        self.assertTrue(all(chunk["text"].strip() for chunk in chunks))

if __name__ == "__main__":
    unittest.main()
