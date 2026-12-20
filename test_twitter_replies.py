import os
import unittest
from unittest.mock import patch

from fetchers import twitterapiio_fetcher as source


@patch.dict(os.environ, {"SOCIAL_PIPELINE_X_PROVIDER": "blipbird", "BLIPBIRD_API_KEY": "test"}, clear=True)
@patch.object(source, "TWITTER_API_KEY", "old")
@patch.object(source.requests, "get")
class ReplyTests(unittest.TestCase):
    def test_exact_limit_stops_before_another_page(self, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = {
            "status": "success", "tweets": [{"id": "8", "text": "ok", "createdAt": "today"}],
            "has_next_page": True, "next_cursor": "more",
        }
        rows = source.fetch_twitter_replies("7", max_items=1)
        self.assertEqual(rows, [{"id": "8", "text": "ok", "timestamp": "today", "source": "twitter"}])
        get.assert_called_once_with(
            "https://api.blipbird.com/twitter/tweet/replies",
            headers={"X-API-Key": "test"}, params={"tweetId": "7"}, timeout=30, allow_redirects=False,
        )

    def test_no_legacy_fallback_or_request_for_zero_limit(self, get):
        self.assertEqual(source.fetch_twitter_replies("7", 0), [])
        del os.environ["BLIPBIRD_API_KEY"]
        self.assertEqual(source.fetch_twitter_replies("7"), [])
        get.assert_not_called()

    def test_legacy_and_repeated_cursor(self, get):
        del os.environ["SOCIAL_PIPELINE_X_PROVIDER"]
        get.return_value.status_code = 200
        get.return_value.json.side_effect = [
            {"status": "success", "tweets": [{"id": i}], "has_next_page": True, "next_cursor": "a"}
            for i in ("8", "9")
        ]
        self.assertEqual(len(source.fetch_twitter_replies("7")), 2)
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "old"})
        self.assertTrue(get.call_args.args[0].startswith("https://api.twitterapi.io/"))
