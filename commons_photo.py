"""Find a licensed Commons photo using public map entity identifiers."""

from dataclasses import dataclass
import json
import re
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
import streamlit as st

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
DEFAULT_USER_AGENT = "DayReplay-SKKU/1.0 (educational location history viewer)"


@dataclass(frozen=True)
class CommonsPhoto:
    image_url: str
    source_url: str
    title: str
    credit: str
    license_name: str
    license_url: str


def _https_url(value, *hosts):
    if value.startswith("//"):
        value = "https:" + value
    parts = urlsplit(value)
    if parts.hostname in hosts and parts.username is None and parts.scheme in {"https", "http"}:
        return parts._replace(scheme="https").geturl()
    return ""


def _photo_from_page(page):
    entries = page.get("imageinfo") or []
    if not entries:
        return None
    info = entries[0]
    if info.get("mime") not in {"image/jpeg", "image/png", "image/webp"}:
        return None
    metadata = info.get("extmetadata", {})

    def text(key):
        html = metadata.get(key, {}).get("value", "")
        if "<" in html:
            return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
        return html.strip()

    license_name = text("LicenseShortName")
    if not re.fullmatch(r"CC BY(?:-SA)? [1-4]\.\d|CC0(?: 1\.0)?|Public domain", license_name, re.I):
        return None
    if text("Restrictions"):
        return None
    credit = text("Attribution") or text("Artist")
    license_url = _https_url(text("LicenseUrl"), "creativecommons.org")
    if license_name.upper().startswith("CC BY") and not (credit and license_url):
        return None
    image_url = _https_url(info.get("thumburl", ""), "upload.wikimedia.org", "thumb.wikimedia.org")
    source_url = _https_url(info.get("descriptionurl", ""), "commons.wikimedia.org")
    if not (image_url and source_url):
        return None
    return CommonsPhoto(
        image_url, source_url, page["title"].removeprefix("File:"),
        credit or "저작자 정보 없음", license_name, license_url,
    )


@st.cache_data(ttl=86400, max_entries=256, show_spinner=False)
def find_commons_photo(commons_title, wikidata_id):
    """Return a reusable photo for a linked Commons file/category or exact Wikidata entity."""
    queries = []
    if commons_title.startswith("File:"):
        queries.append({"titles": commons_title})
    if re.fullmatch(r"Q[1-9]\d*", wikidata_id):
        queries.append({
            "generator": "search", "gsrsearch": f"haswbstatement:P180={wikidata_id}",
            "gsrnamespace": 6, "gsrlimit": 8,
        })
    if commons_title.startswith("Category:"):
        queries.append({
            "generator": "categorymembers", "gcmtitle": commons_title,
            "gcmtype": "file", "gcmlimit": 8,
        })

    for query in queries:
        params = {
            "action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime", "iiurlwidth": 480,
            "iiextmetadatafilter": "Attribution|Artist|LicenseShortName|LicenseUrl|Restrictions",
            **query,
        }
        request = Request(
            f"{COMMONS_API}?{urlencode(params)}",
            headers={"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"},
        )
        with urlopen(request, timeout=5) as response:
            data = json.load(response)
        if "error" in data:
            raise ValueError("Commons rejected the photo query.")
        for page in sorted(data.get("query", {}).get("pages", []), key=lambda item: item.get("index", 0)):
            photo = _photo_from_page(page)
            if photo:
                return photo
    return None
