import os
import sqlite3
import unittest

from werkzeug.security import check_password_hash

import database
from youtube_utils import extract_video_id
from ai_utils import summarize_transcript

TEST_DB = "test_database.db"


def make_video(n=1):
    return {
        "video_id": "video" + str(n).zfill(6),
        "url": "https://www.youtube.com/watch?v=video" + str(n).zfill(6),
        "title": "Video " + str(n),
        "thumbnail": "https://img.youtube.com/vi/x/hqdefault.jpg",
    }


def make_summary():
    return {
        "short_summary": "A short summary.",
        "key_points": ["Point 1", "Point 2"],
        "technical_terms": [{"term": "Variable", "meaning": "A named box for a value."}],
        "main_lessons": ["Lesson 1"],
    }


class TestExtractVideoId(unittest.TestCase):
    def test_normal_link(self):
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        self.assertEqual(extract_video_id(url), "dQw4w9WgXcQ")

    def test_short_link(self):
        self.assertEqual(extract_video_id("https://youtu.be/dQw4w9WgXcQ"), "dQw4w9WgXcQ")

    def test_link_with_extra_parameters(self):
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s"
        self.assertEqual(extract_video_id(url), "dQw4w9WgXcQ")

    def test_embed_and_shorts_links(self):
        self.assertEqual(extract_video_id("https://www.youtube.com/embed/dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ"), "dQw4w9WgXcQ")

    def test_link_without_https(self):
        self.assertEqual(extract_video_id("www.youtube.com/watch?v=dQw4w9WgXcQ"), "dQw4w9WgXcQ")

    def test_invalid_links_return_none(self):
        self.assertIsNone(extract_video_id("https://www.google.com"))
        self.assertIsNone(extract_video_id("hello"))
        self.assertIsNone(extract_video_id("https://www.youtube.com/watch?v=short"))
        self.assertIsNone(extract_video_id(""))
        self.assertIsNone(extract_video_id(None))


class TestDatabase(unittest.TestCase):
    def setUp(self):
        database.DATABASE = TEST_DB
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)
        database.init_db()

    def tearDown(self):
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)

    def add_user(self, username="juan"):
        database.create_user(username, username + "@email.com", "secret123")
        return database.get_user_by_username(username)

    # ----- users -----
    def test_create_user_success(self):
        self.assertTrue(database.create_user("juan", "juan@email.com", "secret123"))

    def test_duplicate_username_is_rejected(self):
        database.create_user("juan", "juan@email.com", "secret123")
        self.assertFalse(database.create_user("juan", "other@email.com", "secret123"))

    def test_duplicate_email_is_rejected(self):
        database.create_user("juan", "juan@email.com", "secret123")
        self.assertFalse(database.create_user("juan2", "juan@email.com", "secret123"))

    def test_password_is_hashed(self):
        user = self.add_user()
        self.assertNotEqual(user["password_hash"], "secret123")
        self.assertTrue(check_password_hash(user["password_hash"], "secret123"))
        self.assertFalse(check_password_hash(user["password_hash"], "wrongpassword"))

    def test_get_missing_user_returns_none(self):
        self.assertIsNone(database.get_user_by_username("nobody"))

    # ----- summaries -----
    def test_save_and_get_summary(self):
        user = self.add_user()
        new_id = database.save_summary(user["id"], make_video(1), "transcript text", make_summary())

        record = database.get_summary_by_id(new_id, user["id"])
        self.assertIsNotNone(record)
        self.assertEqual(record["video_title"], "Video 1")
        self.assertEqual(record["summary"]["short_summary"], "A short summary.")
        self.assertEqual(record["summary"]["key_points"], ["Point 1", "Point 2"])

    def test_foreign_key_is_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            database.save_summary(999, make_video(1), "text", make_summary())

    def test_user_cannot_see_another_users_summary(self):
        juan = self.add_user("juan")
        maria = self.add_user("maria")
        new_id = database.save_summary(juan["id"], make_video(1), "text", make_summary())

        self.assertIsNone(database.get_summary_by_id(new_id, maria["id"]))

    def test_history_is_newest_first_and_private(self):
        juan = self.add_user("juan")
        maria = self.add_user("maria")
        for n in (1, 2, 3):
            database.save_summary(juan["id"], make_video(n), "text", make_summary())
        database.save_summary(maria["id"], make_video(4), "text", make_summary())

        titles = [row["video_title"] for row in database.get_user_summaries(juan["id"])]
        self.assertEqual(titles, ["Video 3", "Video 2", "Video 1"])

    def test_history_limit(self):
        user = self.add_user()
        for n in range(1, 8):
            database.save_summary(user["id"], make_video(n), "text", make_summary())

        self.assertEqual(len(database.get_user_summaries(user["id"], limit=5)), 5)
        self.assertEqual(len(database.get_user_summaries(user["id"])), 7)

    def test_history_of_new_user_is_empty(self):
        user = self.add_user()
        self.assertEqual(len(database.get_user_summaries(user["id"])), 0)

    def test_count_summaries(self):
        user = self.add_user()
        self.assertEqual(database.count_user_summaries(user["id"]), 0)
        database.save_summary(user["id"], make_video(1), "text", make_summary())
        database.save_summary(user["id"], make_video(2), "text", make_summary())
        self.assertEqual(database.count_user_summaries(user["id"]), 2)

    def test_count_summaries_since_is_date_and_user_scoped(self):
        juan = self.add_user("juan")
        maria = self.add_user("maria")
        older_id = database.save_summary(juan["id"], make_video(1), "text", make_summary())
        recent_id = database.save_summary(juan["id"], make_video(2), "text", make_summary())
        maria_id = database.save_summary(maria["id"], make_video(3), "text", make_summary())

        conn = database.get_db_connection()
        conn.execute(
            "UPDATE summaries SET created_at = ? WHERE id = ?",
            ("2025-01-01 11:59:59", older_id),
        )
        conn.execute(
            "UPDATE summaries SET created_at = ? WHERE id = ?",
            ("2025-01-01 12:00:00", recent_id),
        )
        conn.execute(
            "UPDATE summaries SET created_at = ? WHERE id = ?",
            ("2025-01-01 12:00:00", maria_id),
        )
        conn.commit()
        conn.close()

        self.assertEqual(
            database.count_user_summaries_since(juan["id"], "2025-01-01 12:00:00"),
            1,
        )

    def test_delete_summary(self):
        juan = self.add_user("juan")
        maria = self.add_user("maria")
        new_id = database.save_summary(juan["id"], make_video(1), "text", make_summary())

        self.assertFalse(database.delete_summary(new_id, maria["id"]))
        self.assertIsNotNone(database.get_summary_by_id(new_id, juan["id"]))

        self.assertTrue(database.delete_summary(new_id, juan["id"]))
        self.assertIsNone(database.get_summary_by_id(new_id, juan["id"]))

        self.assertFalse(database.delete_summary(new_id, juan["id"]))


class TestSummarizeTranscript(unittest.TestCase):
    def test_empty_transcript_returns_error(self):
        summary, error = summarize_transcript("")
        self.assertIsNone(summary)
        self.assertIsNotNone(error)

    def test_blank_transcript_returns_error(self):
        summary, error = summarize_transcript("     ")
        self.assertIsNone(summary)
        self.assertIsNotNone(error)


if __name__ == "__main__":
    unittest.main()