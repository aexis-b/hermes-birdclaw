import json
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

import tools


class ToolsTests(unittest.TestCase):
    def test_extract_and_normalize_tweets(self):
        payload = {
            "data": {
                "bookmarks": [
                    {
                        "id": "123",
                        "full_text": "hello world",
                        "user": {"screen_name": "bkwebster", "name": "Brandon"},
                        "entities": {"urls": [{"expanded_url": "https://example.com/a"}]},
                    },
                    {
                        "legacy": {"full_text": "second tweet", "created_at": "today"},
                        "rest_id": "456",
                        "core": {"user_results": {"result": {"legacy": {"screen_name": "peter"}}}},
                    },
                ]
            }
        }
        rows = tools._normalize_bookmarks(payload)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["tweet_id"], "123")
        self.assertEqual(rows[0]["handle"], "bkwebster")
        self.assertEqual(rows[1]["tweet_id"], "456")
        self.assertEqual(rows[1]["handle"], "peter")

    def test_build_sqlite_index(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with mock.patch.object(tools, "EXPORT_DIR", tmp_path), mock.patch.object(tools, "LATEST_DB", tmp_path / "bookmarks.latest.sqlite3"):
                bookmarks = [
                    {
                        "tweet_id": "1",
                        "handle": "bkwebster",
                        "display_name": "Brandon Webster",
                        "created_at": "2026-01-01T00:00:00Z",
                        "url": "https://x.com/bkwebster/status/1",
                        "text": "taste and systems",
                        "urls": ["https://example.com"],
                        "raw": {"id": "1"},
                    }
                ]
                db_path = tools._build_sqlite_index(bookmarks)
                conn = sqlite3.connect(db_path)
                cur = conn.cursor()
                cur.execute("select count(*) from bookmarks")
                self.assertEqual(cur.fetchone()[0], 1)
                conn.close()

    def test_export_json(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with mock.patch.object(tools, "EXPORT_DIR", tmp_path), mock.patch.object(tools, "LATEST_JSONL", tmp_path / "bookmarks.latest.jsonl"):
                sample = {
                    "tweet_id": "1",
                    "handle": "bkwebster",
                    "display_name": "Brandon",
                    "created_at": "",
                    "url": "",
                    "text": "hello",
                    "urls": [],
                    "raw": {},
                }
                (tmp_path / "bookmarks.latest.jsonl").write_text(json.dumps(sample) + "\n", encoding="utf-8")
                result = json.loads(tools.handle_export({"format": "json"}))
                self.assertTrue(result["ok"])
                self.assertTrue(Path(result["output_path"]).exists())


if __name__ == "__main__":
    unittest.main()
