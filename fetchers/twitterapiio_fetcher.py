import os

import requests
from config import TWITTER_API_KEY

def fetch_twitter_replies(tweet_id: str, max_items: int = 400):
    blipbird = os.getenv("SOCIAL_PIPELINE_X_PROVIDER") == "blipbird"
    key = os.getenv("BLIPBIRD_API_KEY", "").strip() if blipbird else TWITTER_API_KEY
    if not key:
        print("Missing BLIPBIRD_API_KEY" if blipbird else "Missing TWITTER_API_KEY")
        return []
    host = "api.blipbird.com" if blipbird else "api.twitterapi.io"
    url = f"https://{host}/twitter/tweet/replies"
    headers = {
        "X-API-Key": key
    }
    params = {
        "tweetId": tweet_id,
    }

    replies = []
    cursor = ""
    seen_cursors = set()
    while len(replies) < max_items:
        if cursor:
            params["cursor"] = cursor

        try:
            resp = requests.get(url, headers=headers, params=params, timeout=30, allow_redirects=False)
            if 300 <= resp.status_code < 400:
                print("Unexpected redirect while fetching replies")
                break
            resp.raise_for_status()
            data = resp.json()
        except (requests.RequestException, ValueError) as e:
            print(f"Error fetching replies: {e}")
            break

        if data.get("status") != "success":
            print(f"API error: {data.get('message', 'Unknown error')}")
            break

        items = data.get("tweets") or []
        if not items:
            break
        for item in items:
            replies.append({
                "id": item.get("id"),
                "text": item.get("text", ""),
                "timestamp": item.get("createdAt"),
                "source": "twitter"
            })
            if len(replies) >= max_items:
                break

        if not data.get("has_next_page") or not data.get("next_cursor"):
            break
        cursor = data["next_cursor"]
        if cursor in seen_cursors:
            break
        seen_cursors.add(cursor)

    return replies[:max_items]