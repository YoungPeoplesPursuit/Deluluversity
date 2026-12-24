import json
from html import escape
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parent.parent

with (ROOT / "data/content.json").open("r", encoding="utf-8") as f:
    content = json.load(f)

with (ROOT / "data/social_content.json").open("r", encoding="utf-8") as f:
    social_content = json.load(f)

with (ROOT / "data/google_photos.json").open("r", encoding="utf-8") as f:
    google_photos = json.load(f)

with (ROOT / "data/social_overrides.json").open("r", encoding="utf-8") as f:
    social_overrides = json.load(f)


def apply_override(entry):
    entry = entry.copy()
    override = social_overrides.get(entry.get("id"), {})
    for field in ("title", "description", "tags"):
        if field in override:
            entry[field] = override[field]
    entry["tags"] = list(dict.fromkeys([*entry.get("tags", []), "content-creation"]))
    return entry


existing_ids = {entry.get("id") for entry in content if entry.get("id")}
for entry in social_content + google_photos:
    if entry.get("id") not in existing_ids:
        content.append(apply_override(entry))


def addTags(tags):
    result = []
    for tag in tags:
        safe_tag = escape(str(tag), quote=True)
        result.append(
            f'<a href="everything.html?filter={quote(str(tag), safe="")}">#{safe_tag} </a>'
        )
    return "".join(result)


def addLinks(links, linktext):
    result = []
    for link, text in zip(links or [], linktext or []):
        parsed = urlparse(link)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            continue
        result.append(
            f'<a href="{escape(link, quote=True)}" target="_blank" rel="noopener noreferrer">'
            f'{escape(str(text))}</a>'
        )
    return "".join(result)


def instagram_embed_url(entry):
    if entry.get("source") != "instagram":
        return None
    links = entry.get("links") or []
    if not links:
        return None
    parsed = urlparse(links[0])
    if parsed.hostname not in ("instagram.com", "www.instagram.com"):
        return None
    parts = parsed.path.strip("/").split("/")
    if len(parts) < 2 or parts[0] not in ("p", "reel", "tv"):
        return None
    return f"https://www.instagram.com/{parts[0]}/{quote(parts[1], safe='')}/embed/"


def makeCard(entry, everything):
    if everything:
        tags = escape(" ".join(entry.get("tags", [])), quote=True)
        card = f'<div class="card mix-item" data-tags="{tags}">\n'
    else:
        class_name = "card newsroom-item" if entry.get("type") == "newsroom" else "card"
        card = f'<div class="{class_name}"'
        if entry.get("type") == "newsroom":
            published_at = escape(str(entry.get("published_at", "")), quote=True)
            card += f' data-published-at="{published_at}"'
        card += '>\n'
    if entry.get("image"):
        card += f'<img src="{escape(str(entry["image"]), quote=True)}" alt=""> \n '

    embed_url = instagram_embed_url(entry) if not everything else None
    if embed_url:
        card += (
            f'<iframe class="newsroom-embed" src="{embed_url}" title="Instagram post" '
            'loading="lazy" referrerpolicy="strict-origin-when-cross-origin" '
            'allowfullscreen></iframe>\n'
        )

    card += f'<h3>{escape(str(entry.get("title", "")))}</h3>\n'
    card += f'<p>{escape(str(entry.get("description", "")))}</p>\n'
    if entry.get("links"):
        card += f'{addLinks(entry["links"], entry.get("linktext"))}\n'
    newtags = addTags(entry.get("tags", []))
    card += f'{newtags} \n </div> \n'
    return card

# make the cards and move them to the right places
websiteSections = {"everything": []}
pages = {"everything": []}

for entry in content:
    key = f'{entry["type"]}:{entry["category"]}'
    card = makeCard(entry, False)
    everything = makeCard(entry, True)
    if key in websiteSections:
        websiteSections[key].append(card)
    else:
        websiteSections[key]=[card]
    websiteSections["everything"].append(everything)

    if entry['type'] not in pages:
        pages[entry['type']]=[]

    if entry['category'] not in pages[entry['type']]:
        pages[entry['type']].append(entry['category'])

for source in ("instagram", "medium", "google-photos"):
    key = f"newsroom:{source}"
    websiteSections.setdefault(key, [])
    if source not in pages.setdefault("newsroom", []):
        pages["newsroom"].append(source)

def replace_auto_section(document, page, section, cards):
    marker = f"{page}:{section}" if section else page
    start = f"<!-- AUTO:{marker}:start -->"
    end = f"<!-- AUTO:{marker}:end -->"
    if document.count(start) != 1 or document.count(end) != 1:
        raise ValueError(f"Expected one generated section for {page}:{section}")
    before, remainder = document.split(start, 1)
    _, after = remainder.split(end, 1)
    return before + start + "\n" + " ".join(cards) + "\n" + end + after

# now move the cards to the right places
for page in pages:
    html_path = ROOT / f"{page}.html"

    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    if page == 'everything':
        new_html = replace_auto_section(html, "everything", None, websiteSections["everything"])

    else:
        for section in pages[page]:
            html = replace_auto_section(html, page, section, websiteSections[f"{page}:{section}"])
        new_html = html


    with open(html_path, "w", encoding="utf-8") as f:
        f.write(new_html)


