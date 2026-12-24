import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOCIAL_CONTENT_PATH = ROOT / "data/social_content.json"
MEDIUM_RSS_URL = os.getenv("MEDIUM_RSS_URL") or "https://medium.com/feed/@billy.gao"
INSTAGRAM_FIELDS = "id,caption,media_type,permalink,timestamp"
HASHTAG_PATTERN = re.compile(r"#([\w-]+)", re.UNICODE)


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain_text(value):
    parser = TextExtractor()
    parser.feed(value or "")
    return " ".join(" ".join(parser.parts).split())


def local_name(tag):
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def child_text(element, name):
    for child in element:
        if local_name(child.tag) == name:
            return "".join(child.itertext()).strip()
    return ""


def normalized_tag(value):
    value = value.strip().lstrip("#").lower()
    value = re.sub(r"\s+", "-", value)
    return re.sub(r"[^a-z0-9-]", "", value).strip("-")


def tags_from_text(text, categories=()):
    tags = {normalized_tag(tag) for tag in HASHTAG_PATTERN.findall(text or "")}
    tags.update(normalized_tag(category) for category in categories if category)
    tags.discard("")
    tags.add("content-creation")
    return sorted(tags)


def normalized_timestamp(value):
    if not value:
        return ""
    try:
        timestamp = parsedate_to_datetime(value)
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except (TypeError, ValueError, OverflowError):
        return value


def valid_https_url(value):
    parsed = urllib.parse.urlparse(value or "")
    return value if parsed.scheme == "https" and parsed.netloc else None


def parse_medium_feed(xml_content):
    root = ET.fromstring(xml_content)
    entries = []
    for item in (node for node in root.iter() if local_name(node.tag) == "item"):
        link = valid_https_url(child_text(item, "link"))
        if not link:
            continue
        description = child_text(item, "encoded") or child_text(item, "description")
        title = child_text(item, "title") or "Medium article"
        categories = [
            (category.text or "").strip()
            for category in item
            if local_name(category.tag) == "category" and category.text
        ]
        summary = plain_text(description)
        entries.append({
            "id": f"medium:{link}",
            "source": "medium",
            "type": "newsroom",
            "category": "medium",
            "title": title,
            "image": None,
            "description": summary,
            "links": [link],
            "linktext": ["Read on Medium"],
            "tags": tags_from_text(f"{title} {summary}", categories),
            "published_at": normalized_timestamp(child_text(item, "pubDate")),
        })
    return entries


def fetch_medium_feed(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "DeluluversityNewsroom/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return parse_medium_feed(response.read())


def fetch_instagram_media(user_id, access_token, api_version, existing_ids):
    if not re.fullmatch(r"v\d+\.\d+", api_version):
        raise ValueError("INSTAGRAM_GRAPH_API_VERSION must look like vXX.0.")

    url = (
        f"https://graph.instagram.com/{api_version}/"
        f"{urllib.parse.quote(user_id, safe='')}/media"
    )
    params = {
        "fields": INSTAGRAM_FIELDS,
        "access_token": access_token,
        "limit": "100",
    }
    entries = []
    page_count = 0

    while url:
        parsed_url = urllib.parse.urlparse(url)
        if parsed_url.scheme != "https" or parsed_url.hostname != "graph.instagram.com":
            raise RuntimeError("Instagram API returned an unexpected pagination URL.")
        request_url = url
        if params:
            request_url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(request_url)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"Instagram API returned HTTP {error.code}.") from None
        except urllib.error.URLError as error:
            raise RuntimeError(f"Could not reach the Instagram API: {error.reason}") from None

        api_error = payload.get("error")
        if api_error:
            error_code = api_error.get("code", "unknown")
            raise RuntimeError(f"Instagram API error (code {error_code}).")
        media = payload.get("data")
        if not isinstance(media, list):
            raise RuntimeError("Instagram API response did not include a media list.")

        reached_existing_item = False
        for item in media:
            media_id = item.get("id")
            permalink = valid_https_url(item.get("permalink"))
            if not media_id or not permalink:
                continue
            entry_id = f"instagram:{media_id}"
            entries.append({
                "id": entry_id,
                "source": "instagram",
                "type": "newsroom",
                "category": "instagram",
                "title": "Instagram Video" if item.get("media_type") == "VIDEO" else "Instagram Post",
                "image": None,
                "description": item.get("caption") or "",
                "links": [permalink],
                "linktext": ["View on Instagram"],
                "tags": tags_from_text(item.get("caption") or ""),
                "published_at": normalized_timestamp(item.get("timestamp")),
            })
            if entry_id in existing_ids:
                reached_existing_item = True
                break

        if reached_existing_item:
            break
        page_count += 1
        if page_count >= 100:
            raise RuntimeError("Instagram API pagination exceeded 100 pages.")
        url = (payload.get("paging") or {}).get("next")
        params = None

    return entries


def load_existing_entries():
    with SOCIAL_CONTENT_PATH.open("r", encoding="utf-8") as data_file:
        entries = json.load(data_file)
    if not isinstance(entries, list):
        raise ValueError(f"{SOCIAL_CONTENT_PATH} must contain a JSON array.")
    return entries


def save_entries(entries):
    entries.sort(key=lambda entry: entry.get("published_at", ""), reverse=True)
    serialized = json.dumps(entries, ensure_ascii=False, indent=2) + "\n"
    previous = SOCIAL_CONTENT_PATH.read_text(encoding="utf-8")
    if serialized != previous:
        SOCIAL_CONTENT_PATH.write_text(serialized, encoding="utf-8")
        print(f"Saved {len(entries)} imported newsroom entries.")
    else:
        print("Newsroom source data is unchanged.")


def main():
    existing = load_existing_entries()
    merged_by_id = {entry["id"]: entry for entry in existing}

    try:
        medium_entries = fetch_medium_feed(MEDIUM_RSS_URL)
        for entry in medium_entries:
            merged_by_id[entry["id"]] = entry
        print(f"Synced {len(medium_entries)} Medium feed entries.")
    except (OSError, ET.ParseError, ValueError) as error:
        print(
            f"::warning::Medium RSS sync failed; keeping previously imported entries. {error}",
            file=sys.stderr,
        )

    instagram_config = (
        os.getenv("INSTAGRAM_USER_ID"),
        os.getenv("INSTAGRAM_ACCESS_TOKEN"),
        os.getenv("INSTAGRAM_GRAPH_API_VERSION"),
    )
    if all(instagram_config):
        user_id, access_token, api_version = instagram_config
        existing_instagram_ids = {
            entry["id"]
            for entry in merged_by_id.values()
            if entry.get("source") == "instagram"
        }
        instagram_entries = fetch_instagram_media(
            user_id,
            access_token,
            api_version,
            existing_instagram_ids,
        )
        for entry in instagram_entries:
            merged_by_id[entry["id"]] = entry
        print(f"Synced {len(instagram_entries)} Instagram entries.")
    elif any(instagram_config):
        raise RuntimeError(
            "Instagram is only partially configured. Set INSTAGRAM_USER_ID, "
            "INSTAGRAM_ACCESS_TOKEN, and INSTAGRAM_GRAPH_API_VERSION."
        )
    else:
        print(
            "::notice::Instagram sync skipped; configure its two GitHub Secrets "
            "and INSTAGRAM_GRAPH_API_VERSION repository variable to enable it."
        )

    save_entries(list(merged_by_id.values()))


if __name__ == "__main__":
    main()
