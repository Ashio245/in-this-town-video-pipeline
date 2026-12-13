"""Offline checks: duplicate prevention and ambiguous-send recovery."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import api_comments as comments
from pipeline import read_json, write_json


class CommentsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.patches = [patch.object(comments, "LEDGER", root / "ledger.json"),
                        patch.object(comments, "INBOX", root / "inbox.json"),
                        patch.object(comments, "Lock"), patch.object(comments, "Client"),
                        patch.object(comments, "active_platforms", return_value=["youtube", "facebook"])]
        self.mocks = [p.start() for p in self.patches]
        self.client = self.mocks[3].return_value
        self.client.owner = "owner"
        self.client.replies.return_value = iter([])
        self.client.post.return_value = "sent-id"
        write_json(comments.INBOX, {"comments": [{"key": "reply:youtube:parent", "platform": "youtube",
                   "id": "parent", "post_id": "video", "text": "Great video"}]})
        self.draft = root / "draft.json"
        write_json(self.draft, [{"key": "reply:youtube:parent", "reply": "Thanks for watching!"}])

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def test_starter_once(self):
        comments.starter("youtube", "video", "Episode question", "episode-a")
        comments.starter("youtube", "video", "Episode question", "episode-a")
        self.client.post.assert_called_once_with("video", "Episode question", starter=True)

    def test_reply_once(self):
        comments.apply(self.draft)
        comments.apply(self.draft)
        self.client.post.assert_called_once_with("parent", "Thanks for watching!")

    def test_ambiguous_send_never_retried(self):
        self.client.post.side_effect = TimeoutError("unknown outcome")
        with self.assertRaises(TimeoutError):
            comments.apply(self.draft)
        comments.apply(self.draft)
        self.assertEqual(self.client.post.call_count, 1)
        self.assertEqual(read_json(comments.LEDGER)["reply:youtube:parent"]["status"], "pending")

    def test_existing_remote_reply_skipped(self):
        self.client.replies.return_value = iter([("prior-reply", "owner", "Already answered")])
        comments.apply(self.draft)
        self.client.post.assert_not_called()

    def test_unknown_target_rejected(self):
        write_json(self.draft, [{"key": "reply:youtube:other-account", "reply": "Hello"}])
        with self.assertRaises(KeyError):
            comments.apply(self.draft)
        self.client.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
