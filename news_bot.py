import argparse
import html
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from urllib.parse import quote_plus, urljoin

import requests
from dotenv import load_dotenv


load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))
MAX_CANDIDATES = int(os.getenv("MAX_CANDIDATES_PER_SECTION", "15"))
ITEMS_PER_SECTION = int(os.getenv("ITEMS_PER_SECTION", "10"))
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "2"))
TELEGRAM_LONG_POLL_TIMEOUT = int(os.getenv("TELEGRAM_LONG_POLL_TIMEOUT_SECONDS", "20"))
TELEGRAM_MESSAGE_LIMIT = int(os.getenv("TELEGRAM_MESSAGE_LIMIT", "3800"))
LINK_FETCH_TIMEOUT = int(os.getenv("LINK_FETCH_TIMEOUT_SECONDS", "8"))
NEWS_HISTORY_FILE = os.getenv("NEWS_HISTORY_FILE", "news_history.json")
NEWS_FRESHNESS_HOURS = int(os.getenv("NEWS_FRESHNESS_HOURS", "30"))
APP_URL = os.getenv("OPENROUTER_APP_URL")
APP_NAME = os.getenv("OPENROUTER_APP_NAME")
ABP_MARATHI_NEWS_URL = os.getenv("ABP_MARATHI_NEWS_URL", "https://marathi.abplive.com/news")
LOKMAT_NEWS_URL = os.getenv("LOKMAT_NEWS_URL", "https://www.lokmat.com/maharashtra/")
BLOCKED_DOMAINS = (
    "facebook.com",
    "m.facebook.com",
    "instagram.com",
    "x.com",
    "twitter.com",
    "youtube.com",
    "youtu.be",
)

SECTION_CONFIG = [
    {
        "title": "MAHARASHTRA POLITICS & CURRENT AFFAIRS",
        "kind": "current_affairs",
        "query": (
            "top Maharashtra current affairs politics government policy elections law and order "
            "in the last 24 hours site:loksatta.com OR site:lokmat.com OR site:marathi.abplive.com "
            "OR site:thehindu.com OR site:indianexpress.com OR site:timesofindia.indiatimes.com"
        ),
    },
    {
        "title": "NAGPUR NEWS",
        "kind": "current_affairs",
        "query": (
            "top Nagpur news in the last 24 hours Nagpur Municipal Corporation Nagpur police "
            "Nagpur development courts Vidarbha site:thelivenagpur.com OR site:nagpurtoday.in"
        ),
    },
    {
        "title": "SUPREME COURT OF INDIA",
        "kind": "legal",
        "query": (
            "Supreme Court of India judgment order hearing legal news last 24 hours "
            "site:livelaw.in OR site:barandbench.com OR site:sci.gov.in OR site:main.sci.gov.in"
        ),
    },
    {
        "title": "BOMBAY HIGH COURT",
        "kind": "legal",
        "query": (
            "Bombay High Court Mumbai Nagpur bench Aurangabad bench Goa bench judgment order legal news "
            "last 24 hours site:livelaw.in OR site:barandbench.com OR site:bombayhighcourt.nic.in"
        ),
    },
    {
        "title": "OTHER COURTS & TRIBUNALS",
        "kind": "legal",
        "query": (
            "India High Court NCLT NCLAT NGT CESTAT tribunal district court judgment order legal news "
            "last 24 hours site:livelaw.in OR site:barandbench.com"
        ),
    },
    {
        "title": "LEGAL & REGULATORY UPDATES",
        "kind": "legal",
        "query": (
            "India legal industry Bar Council of India law ministry legislation legal regulation "
            "news in the last 24 hours site:livelaw.in OR site:barandbench.com OR site:lawmin.gov.in"
        ),
    },
    {
        "title": "INDIAN BUSINESS & MARKETS",
        "kind": "business",
        "query": (
            "India business economy markets RBI SEBI corporate earnings policy news last 24 hours "
            "site:moneycontrol.com OR site:economictimes.indiatimes.com OR site:business-standard.com "
            "OR site:livemint.com"
        ),
    },
    {
        "title": "GLOBAL FINANCE: BLACKROCK & STATE STREET",
        "kind": "business",
        "query": (
            "BlackRock State Street asset management ETF voting stewardship markets news last 24 hours "
            "site:reuters.com OR site:bloomberg.com OR site:ft.com OR site:prnewswire.com"
        ),
    },
    {
        "title": "LEGAL TECH INDIA",
        "kind": "legal_tech_india",
        "items": 5,
        "query": (
            "India legal tech eCourts online dispute resolution legal AI law firms courts technology "
            "news last 7 days site:livelaw.in OR site:barandbench.com OR site:medianama.com "
            "OR site:inc42.com OR site:entrackr.com"
        ),
    },
    {
        "title": "LEGAL TECH GLOBAL",
        "kind": "legal_tech_global",
        "items": 5,
        "query": (
            "legal tech global eDiscovery law firm technology legal AI funding courts technology "
            "news last 7 days site:law.com OR site:legaltechnews.com OR site:artificiallawyer.com "
            "OR site:reuters.com"
        ),
    },
    {
        "title": "ARTIFICIAL INTELLIGENCE & LAW",
        "kind": "ai_law",
        "items": 3,
        "query": (
            "artificial intelligence law regulation courts copyright liability legal profession "
            "news last 7 days site:reuters.com OR site:livelaw.in OR site:barandbench.com "
            "OR site:theverge.com OR site:techcrunch.com"
        ),
    },
    {
        "title": "UTILITIES, PETROL, IRAN-USA WATCH",
        "kind": "current_affairs",
        "query": (
            "India petrol diesel oil prices utilities power tariff Iran USA conflict Strait of Hormuz "
            "news impact India last 24 hours site:reuters.com OR site:thehindu.com OR "
            "site:indianexpress.com OR site:economictimes.indiatimes.com"
        ),
    },
]

MORNING_SOURCE_KEYS = (
    "lokmat",
    "abp",
    "MAHARASHTRA POLITICS & CURRENT AFFAIRS",
    "NAGPUR NEWS",
    "SUPREME COURT OF INDIA",
    "BOMBAY HIGH COURT",
    "OTHER COURTS & TRIBUNALS",
)

NIGHT_SOURCE_KEYS = (
    "LEGAL & REGULATORY UPDATES",
    "INDIAN BUSINESS & MARKETS",
    "GLOBAL FINANCE: BLACKROCK & STATE STREET",
    "LEGAL TECH INDIA",
    "LEGAL TECH GLOBAL",
    "ARTIFICIAL INTELLIGENCE & LAW",
    "UTILITIES, PETROL, IRAN-USA WATCH",
)


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript"}:
            self.skip_depth += 1
        if tag in {"h1", "h2", "h3", "h4", "p", "div", "li", "br"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self.skip_depth:
            self.skip_depth -= 1
        if tag in {"h1", "h2", "h3", "h4", "p", "div", "li"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip_depth:
            text = collapse_whitespace(html.unescape(data))
            if text:
                self.parts.append(text)

    def text(self) -> str:
        return "\n".join(part.strip() for part in self.parts if part.strip())


class LinkExtractor(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.links = []
        self.current_href = None
        self.current_text = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag != "a":
            return
        attrs_dict = dict(attrs)
        href = attrs_dict.get("href")
        if href:
            self.current_href = urljoin(self.base_url, href)
            self.current_text = []

    def handle_data(self, data: str) -> None:
        if self.current_href:
            self.current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != "a" or not self.current_href:
            return

        text = collapse_whitespace(" ".join(self.current_text))
        self.links.append({"text": text, "href": self.current_href})
        self.current_href = None
        self.current_text = []


def validate_environment() -> None:
    validate_telegram_environment()
    missing = [
        name
        for name, value in (
            ("TAVILY_API_KEY", TAVILY_API_KEY),
            ("OPENROUTER_API_KEY", OPENROUTER_API_KEY),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


def log_event(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)


def validate_telegram_environment() -> None:
    missing = [
        name
        for name, value in (
            ("TELEGRAM_BOT_TOKEN", TELEGRAM_BOT_TOKEN),
            ("TELEGRAM_CHAT_ID", TELEGRAM_CHAT_ID),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


def tavily_headers() -> Dict[str, str]:
    return {"Content-Type": "application/json"}


def parse_published_datetime(value: str) -> Optional[datetime]:
    if not value or value == "Unknown time":
        return None

    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"

    try:
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo:
            return parsed.astimezone().replace(tzinfo=None)
        return parsed
    except ValueError:
        pass

    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo:
            return parsed.astimezone().replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError):
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d %b, %y : %I:%M %p"):
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue

    return None


def strip_google_news_source(title: str) -> str:
    return re.sub(r"\s+-\s+[^-]+$", "", title).strip()


def fetch_google_news_candidates(query: str, limit: int) -> List[Dict[str, str]]:
    rss_url = (
        "https://news.google.com/rss/search?"
        f"q={quote_plus(query + ' when:1d')}&hl=en-IN&gl=IN&ceid=IN:en"
    )
    response = requests.get(
        rss_url,
        headers={"User-Agent": "Mozilla/5.0 telegram-news-bot"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    candidates = []
    seen_titles = set()

    for item in root.findall("./channel/item"):
        title = collapse_whitespace(item.findtext("title") or "")
        url = (item.findtext("link") or "").strip()
        published_at = (item.findtext("pubDate") or "").strip()
        description = collapse_whitespace(telegram_plain_text(item.findtext("description") or ""))
        source_node = item.find("source")
        source = source_node.text.strip() if source_node is not None and source_node.text else "Google News"

        if not title or not url or not is_fresh_published_at(published_at):
            continue

        normalized_title = strip_google_news_source(title).casefold()
        if normalized_title in seen_titles:
            continue
        seen_titles.add(normalized_title)

        candidates.append(
            {
                "title": strip_google_news_source(title),
                "link": url,
                "source": source,
                "published_at": published_at,
                "content": description,
            }
        )
        if len(candidates) >= limit:
            break

    return candidates


def is_fresh_published_at(value: str) -> bool:
    published_at = parse_published_datetime(value)
    if not published_at:
        return False

    return published_at >= datetime.now() - timedelta(hours=NEWS_FRESHNESS_HOURS)


def fetch_article_candidates(query: str, limit: int) -> List[Dict[str, str]]:
    payload = {
        "api_key": TAVILY_API_KEY,
        "query": query,
        "search_depth": "advanced",
        "topic": "news",
        "days": 1,
        "max_results": limit,
        "include_answer": False,
        "include_raw_content": False,
    }
    response = requests.post(
        "https://api.tavily.com/search",
        json=payload,
        headers=tavily_headers(),
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()

    results = data.get("results", [])
    deduped = []
    seen_titles = set()
    stale_count = 0

    for item in results:
        title = (item.get("title") or "").strip()
        url = (item.get("url") or "").strip()
        content = collapse_whitespace(item.get("content") or "")
        source = infer_source(item)
        published_at = item.get("published_date") or "Unknown time"

        if not title or not url:
            continue
        if is_blocked_url(url):
            continue
        if not is_fresh_published_at(published_at):
            stale_count += 1
            continue

        normalized_title = title.casefold()
        if normalized_title in seen_titles:
            continue
        seen_titles.add(normalized_title)

        deduped.append(
            {
                "title": title,
                "link": url,
                "source": source,
                "published_at": published_at,
                "content": content,
            }
        )

    if stale_count:
        log_event(f"Dropped {stale_count} stale/undated Tavily results for query: {query[:80]}")

    if not deduped:
        try:
            deduped = fetch_google_news_candidates(query, limit)
            if deduped:
                log_event(f"Using Google News RSS fallback with {len(deduped)} fresh results for query: {query[:80]}")
        except Exception as exc:
            log_event(f"Google News RSS fallback failed for query {query[:80]}: {exc}")

    return deduped


def is_blocked_url(url: str) -> bool:
    lowered = url.casefold()
    return any(domain in lowered for domain in BLOCKED_DOMAINS)


def html_meta_content(page: str, property_name: str) -> str:
    patterns = [
        rf'<meta\s+[^>]*(?:property|name)=["\']{re.escape(property_name)}["\'][^>]*content=["\']([^"\']+)["\']',
        rf'<meta\s+[^>]*content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']{re.escape(property_name)}["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, page, flags=re.IGNORECASE)
        if match:
            return html.unescape(match.group(1)).strip()
    return ""


def iter_json_ld_articles(value):
    if isinstance(value, list):
        for item in value:
            yield from iter_json_ld_articles(item)
        return

    if not isinstance(value, dict):
        return

    item_type = value.get("@type")
    item_types = item_type if isinstance(item_type, list) else [item_type]
    if any(str(candidate).lower() == "newsarticle" for candidate in item_types):
        yield value

    for child in value.values():
        if isinstance(child, (dict, list)):
            yield from iter_json_ld_articles(child)


def extract_json_ld_articles(page: str) -> List[Dict[str, str]]:
    articles = []
    script_pattern = re.compile(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        flags=re.IGNORECASE | re.DOTALL,
    )

    for match in script_pattern.finditer(page):
        raw_json = html.unescape(match.group(1).strip())
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError:
            continue

        for article in iter_json_ld_articles(data):
            title = collapse_whitespace(str(article.get("headline") or article.get("name") or ""))
            url = str(article.get("url") or "")
            published_at = str(article.get("datePublished") or article.get("dateModified") or "")
            content = collapse_whitespace(str(article.get("description") or ""))

            if title and url and published_at:
                articles.append(
                    {
                        "title": title,
                        "link": url,
                        "published_at": published_at,
                        "content": content,
                    }
                )

    return articles


def fetch_source_page(url: str) -> str:
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0 telegram-news-bot"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.text


def fetch_article_page_candidate(url: str, source: str) -> Optional[Dict[str, str]]:
    try:
        page = fetch_source_page(url)
    except requests.RequestException as exc:
        log_event(f"Could not fetch article page {url}: {exc}")
        return None

    title = html_meta_content(page, "og:title") or html_meta_content(page, "twitter:title")
    published_at = (
        html_meta_content(page, "article:published_time")
        or html_meta_content(page, "datePublished")
        or html_meta_content(page, "Last-Modified")
    )
    content = html_meta_content(page, "og:description") or html_meta_content(page, "description")

    if not title or not published_at or not is_fresh_published_at(published_at):
        return None

    return {
        "title": title,
        "link": url,
        "source": source,
        "published_at": published_at,
        "content": content,
    }


def fetch_source_candidates(category_url: str, source: str, allowed_domains: tuple, limit: int) -> List[Dict[str, str]]:
    page = fetch_source_page(category_url)
    candidates = []
    seen_urls = set()
    stale_count = 0

    for article in extract_json_ld_articles(page):
        url = article["link"].strip()
        if not any(domain in url for domain in allowed_domains):
            continue
        if url in seen_urls:
            continue
        if not is_fresh_published_at(article["published_at"]):
            stale_count += 1
            continue

        seen_urls.add(url)
        candidates.append({**article, "source": source})
        if len(candidates) >= limit:
            break

    if len(candidates) < limit:
        parser = LinkExtractor(category_url)
        parser.feed(page)
        for link in parser.links:
            url = link["href"].split("#")[0]
            if url in seen_urls:
                continue
            if not any(domain in url for domain in allowed_domains):
                continue
            if is_blocked_url(url):
                continue

            article = fetch_article_page_candidate(url, source)
            if not article:
                stale_count += 1
                continue

            seen_urls.add(url)
            candidates.append(article)
            if len(candidates) >= limit:
                break

    if stale_count:
        log_event(f"Dropped {stale_count} stale/undated source-page results from {source}")

    return candidates


def fetch_abp_marathi_news(limit: int) -> List[Dict[str, str]]:
    return fetch_source_candidates(
        ABP_MARATHI_NEWS_URL,
        "ABP Majha",
        ("marathi.abplive.com/news/",),
        limit,
    )


def fetch_lokmat_live_updates(limit: int) -> List[Dict[str, str]]:
    return fetch_source_candidates(
        LOKMAT_NEWS_URL,
        "Lokmat",
        ("lokmat.com/",),
        limit,
    )


def candidate_key(item: Dict[str, str]) -> str:
    title = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", item.get("title", "").casefold())
    title_words = title.split()
    domain = infer_source({"url": item.get("link", "")})
    return f"{domain}|{' '.join(title_words[:12])}"


def title_tokens(title: str) -> frozenset:
    words = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", title.casefold()).split()
    stopwords = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "this",
        "that",
        "news",
        "live",
        "updates",
        "update",
        "breaking",
        "latest",
        "marathi",
        "महाराष्ट्र",
        "बातम्या",
        "लाईव्ह",
    }
    return frozenset(word for word in words if len(word) > 2 and word not in stopwords)


def is_similar_to_seen(tokens: frozenset, seen: set) -> bool:
    if not tokens:
        return False

    for seen_value in seen:
        if not isinstance(seen_value, frozenset) or not seen_value:
            continue

        overlap = len(tokens & seen_value)
        smaller = min(len(tokens), len(seen_value))
        if smaller and overlap / smaller >= 0.7:
            return True

    return False


def dedupe_against_seen(candidates: List[Dict[str, str]], seen: set) -> List[Dict[str, str]]:
    unique = []

    for item in candidates:
        key = candidate_key(item)
        url = item.get("link", "").strip().casefold()
        tokens = title_tokens(item.get("title", ""))

        if key in seen or url in seen or is_similar_to_seen(tokens, seen):
            continue

        seen.add(key)
        if tokens:
            seen.add(tokens)
        if url:
            seen.add(url)
        unique.append(item)

    return unique


def today_history_key() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def load_seen_history() -> set:
    try:
        with open(NEWS_HISTORY_FILE, "r", encoding="utf-8") as history_file:
            history = json.load(history_file)
    except FileNotFoundError:
        return set()
    except (json.JSONDecodeError, OSError) as exc:
        log_event(f"Could not read news history: {exc}")
        return set()

    entries = history.get(today_history_key(), [])
    if not isinstance(entries, list):
        return set()

    return {entry for entry in entries if isinstance(entry, str)}


def save_seen_history(seen: set) -> None:
    try:
        with open(NEWS_HISTORY_FILE, "r", encoding="utf-8") as history_file:
            history = json.load(history_file)
    except (FileNotFoundError, json.JSONDecodeError):
        history = {}
    except OSError as exc:
        log_event(f"Could not read news history before save: {exc}")
        history = {}

    serializable_seen = sorted(value for value in seen if isinstance(value, str))
    history[today_history_key()] = serializable_seen

    try:
        with open(NEWS_HISTORY_FILE, "w", encoding="utf-8") as history_file:
            json.dump(history, history_file, ensure_ascii=False, indent=2, sort_keys=True)
    except OSError as exc:
        log_event(f"Could not save news history: {exc}")


def enrich_legal_candidate_links(candidates: List[Dict[str, str]]) -> List[Dict[str, str]]:
    enriched = []

    for item in candidates:
        item = dict(item)
        item["judgment_link"] = find_judgment_or_order_link(item.get("link", ""))
        enriched.append(item)

    return enriched


def find_judgment_or_order_link(article_url: str) -> str:
    if not article_url:
        return ""

    lowered_url = article_url.casefold()
    if any(marker in lowered_url for marker in ("judgment", "judgement", "order", ".pdf", "sci.gov.in")):
        return article_url

    try:
        response = requests.get(
            article_url,
            headers={"User-Agent": "Mozilla/5.0 telegram-news-bot"},
            timeout=LINK_FETCH_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException:
        return ""

    parser = LinkExtractor(article_url)
    parser.feed(response.text)

    priority_terms = (
        "judgment",
        "judgement",
        "read judgment",
        "read judgement",
        "order",
        "download",
        "pdf",
    )

    for link in parser.links:
        combined = f"{link['text']} {link['href']}".casefold()
        if any(term in combined for term in priority_terms):
            return link["href"]

    return ""


def collapse_whitespace(value: str) -> str:
    return " ".join(value.split())


def infer_source(item: Dict[str, str]) -> str:
    if item.get("source"):
        return str(item["source"]).strip()
    if item.get("url"):
        domain = str(item["url"]).split("/")[2]
        return domain.replace("www.", "")
    return "Unknown source"


def format_candidates_for_prompt(candidates: List[Dict[str, str]]) -> str:
    return "\n".join(
        (
            f"{index}. Title: {item['title']}\n"
            f"   Source: {item['source']}\n"
            f"   Published: {item['published_at']}\n"
            f"   URL: {item['link']}\n"
            f"   Judgment/Order URL: {item.get('judgment_link') or 'Not found'}\n"
            f"   Snippet: {item['content'][:500]}"
        )
        for index, item in enumerate(candidates, start=1)
    )


def openrouter_headers() -> Dict[str, str]:
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    if APP_URL:
        headers["HTTP-Referer"] = APP_URL
    if APP_NAME:
        headers["X-Title"] = APP_NAME

    return headers


def call_openrouter(system_prompt: str, user_prompt: str) -> str:
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        json=payload,
        headers=openrouter_headers(),
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected OpenRouter response: {data}") from exc


def generate_section_digest(
    section_title: str,
    section_kind: str,
    candidates: List[Dict[str, str]],
    item_count: int,
) -> str:
    if not candidates:
        return (
            f"<b>{html.escape(section_title)}</b>\n"
            "1. No reliable items were found for this section in the latest fetch."
        )

    system_prompt = (
        "You prepare a practical current-affairs and legal-risk digest for an Indian lawyer in Nagpur. "
        "Use only the supplied candidate articles. Do not add facts, links, or claims not present in the input. "
        "Do not repeat the same underlying event. Prefer diverse, high-signal items. "
        "Never use Facebook, Instagram, X/Twitter, YouTube, or social posts as news sources. "
        "Write in a way that helps a lawyer understand advisory relevance, litigation relevance, compliance impact, "
        "or client/business impact."
    )
    if section_kind == "legal":
        section_instruction = (
            "For every legal item, identify the court/forum, legal issue, practical effect, and whether a judgment/order "
            "link is available. If 'Judgment/Order URL' is provided, use that exact link and label it "
            "'Read judgment/order'. If not provided, use the candidate article URL and label it 'Read report'. "
            "Do not invent a judgment link."
        )
    elif section_kind == "business":
        section_instruction = (
            "For business items, explain investor, regulatory, market, corporate governance, or client advisory relevance."
        )
    elif section_kind in {"legal_tech_india", "legal_tech_global", "ai_law"}:
        section_instruction = (
            "Focus on legal technology, courts technology, law-firm technology, legal AI, access to justice, "
            "data/privacy risk, litigation impact, and practical implications for lawyers."
        )
    else:
        section_instruction = (
            "For current-affairs items, explain practical relevance for citizens, businesses, lawyers, or policy watchers."
        )

    user_prompt = f"""
Section: {section_title}
Required items: {item_count}
Perspective: lawyer-focused, practical, non-repetitive.

{section_instruction}

Return a spaced Telegram-ready digest.
Formatting rules:
1. First line must be exactly: <b>{section_title}</b>
2. Then output up to {item_count} distinct items. Never repeat the same story.
3. Use exactly this format for each item:
   N. Headline: concise headline
   Summary: 2-3 factual sentences with the important facts.
   Why it matters: one practical lawyer/client/business implication.
   Link: Read report - URL
4. For legal items with a Judgment/Order URL, use:
   Link: Read judgment/order - Judgment/Order URL
5. Put one blank line between items.
6. No markdown bullets, no extra commentary.
7. Include an exact candidate URL for every item.

Candidate articles:
{format_candidates_for_prompt(candidates)}
""".strip()

    return call_openrouter(system_prompt, user_prompt)


def generate_lokmat_live_digest(candidates: List[Dict[str, str]]) -> str:
    if not candidates:
        return (
            "<b>LOKMAT LIVE UPDATES</b>\n"
            f"1. No Lokmat updates newer than {NEWS_FRESHNESS_HOURS} hours were found in the latest fetch."
        )

    return generate_marathi_bilingual_digest("LOKMAT LIVE UPDATES", candidates, LOKMAT_NEWS_URL)


def generate_marathi_bilingual_digest(section_title: str, candidates: List[Dict[str, str]], fallback_link: str) -> str:
    if not candidates:
        return f"<b>{html.escape(section_title)}</b>\n1. No Marathi updates were found in the latest fetch."

    system_prompt = (
        "You prepare bilingual Marathi-to-English news digests for an Indian lawyer. "
        "Use only the supplied Marathi news updates. Do not invent facts. "
        "Preserve the original Marathi meaning and translate accurately into concise English. "
        "Do not repeat the same underlying story."
    )
    user_prompt = f"""
Source: {section_title}
Required items: {ITEMS_PER_SECTION}

Return a Telegram-ready bilingual digest.
Formatting rules:
1. First line must be exactly: <b>{section_title}</b>
2. For each item, use exactly this format:
   N. Marathi: original Marathi headline
   Marathi Summary: short Marathi summary
   English: concise English translation of the headline and summary
   Why it matters: practical relevance for a lawyer, citizen, business, or policy watcher
   Time: published time if available
   Link: URL
3. Marathi must be on top and English translation below.
4. Put one blank line between items.
5. Use only the supplied updates. Do not fabricate missing details.
6. Include the exact candidate URL. If missing, use this source link: {fallback_link}

Updates:
{format_candidates_for_prompt(candidates)}
""".strip()

    return call_openrouter(system_prompt, user_prompt)


def normalize_digest_slot(slot: str) -> str:
    if slot == "auto":
        return "morning" if datetime.now().hour < 12 else "night"
    return slot


def slot_label(slot: str) -> str:
    return {
        "full": "Full",
        "morning": "Morning",
        "night": "Night",
    }.get(slot, slot.title())


def source_enabled(slot: str, key: str) -> bool:
    if slot == "full":
        return True
    if slot == "morning":
        return key in MORNING_SOURCE_KEYS
    if slot == "night":
        return key in NIGHT_SOURCE_KEYS
    return True


def slot_coverage(slot: str) -> str:
    if slot == "morning":
        return "Coverage: Lokmat, ABP Marathi, Maharashtra, Nagpur, Supreme Court, Bombay High Court, and other courts."
    if slot == "night":
        return "Coverage: legal/regulatory updates, Indian business, global finance, legal tech, AI and law, utilities, petrol, and geopolitics."
    return "Coverage: Marathi updates, Maharashtra, Nagpur, courts, business, markets, utilities, and geopolitics."


def build_digest_messages(slot: str = "full") -> List[str]:
    slot = normalize_digest_slot(slot)
    now = datetime.now()
    header = (
        f"<b>{slot_label(slot)} Legal Digest</b>\n"
        f"{now.strftime('%A, %d %B %Y')}\n"
        f"{slot_coverage(slot)}"
    )
    messages = [header]

    seen_events = load_seen_history()

    if source_enabled(slot, "lokmat"):
        log_event("Fetching Lokmat live updates")
        lokmat_updates = dedupe_against_seen(fetch_lokmat_live_updates(MAX_CANDIDATES), seen_events)
        log_event(f"Fetched {len(lokmat_updates)} Lokmat live updates")
        log_event("Generating Lokmat bilingual digest")
        messages.append(generate_lokmat_live_digest(lokmat_updates))
        log_event("Generated Lokmat bilingual digest")

    if source_enabled(slot, "abp"):
        log_event("Fetching ABP Marathi news")
        abp_updates = dedupe_against_seen(fetch_abp_marathi_news(MAX_CANDIDATES), seen_events)
        log_event(f"Fetched {len(abp_updates)} ABP Marathi updates")
        log_event("Generating ABP Marathi bilingual digest")
        messages.append(generate_marathi_bilingual_digest("ABP MARATHI NEWS", abp_updates, ABP_MARATHI_NEWS_URL))
        log_event("Generated ABP Marathi bilingual digest")

    for section in SECTION_CONFIG:
        if not source_enabled(slot, section["title"]):
            continue

        item_count = section.get("items", ITEMS_PER_SECTION)
        candidate_limit = max(MAX_CANDIDATES, item_count * 3)
        log_event(f"Fetching candidates for {section['title']}")
        candidates = dedupe_against_seen(fetch_article_candidates(section["query"], candidate_limit), seen_events)
        if section["kind"] == "legal":
            log_event(f"Finding judgment/order links for {section['title']}")
            candidates = enrich_legal_candidate_links(candidates)
        log_event(f"Fetched {len(candidates)} candidates for {section['title']}")
        log_event(f"Generating digest section {section['title']}")
        section_digest = generate_section_digest(section["title"], section["kind"], candidates, item_count)
        messages.append(section_digest)
        log_event(f"Generated digest section {section['title']}")

    save_seen_history(seen_events)
    return messages


def telegram_api(method: str, payload: Dict) -> Dict:
    response = requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/{method}",
        json=payload,
        timeout=REQUEST_TIMEOUT,
    )
    try:
        response.raise_for_status()
    except requests.HTTPError as exc:
        raise RuntimeError(safe_http_error(response, method)) from exc

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error for {method}: {result}")

    return result


def safe_http_error(response: requests.Response, method: str) -> str:
    try:
        details = response.json()
    except ValueError:
        details = response.text
    return f"{response.status_code} Telegram API error for {method}: {details}"


def telegram_plain_text(text: str) -> str:
    plain = text.replace("<b>", "").replace("</b>", "")
    return html.unescape(plain)


def split_telegram_text(text: str) -> List[str]:
    chunks = []
    current = ""

    for line in text.splitlines():
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) <= TELEGRAM_MESSAGE_LIMIT:
            current = candidate
            continue

        if current:
            chunks.append(current)

        while len(line) > TELEGRAM_MESSAGE_LIMIT:
            chunks.append(line[:TELEGRAM_MESSAGE_LIMIT])
            line = line[TELEGRAM_MESSAGE_LIMIT:]

        current = line

    if current:
        chunks.append(current)

    return chunks or [text[:TELEGRAM_MESSAGE_LIMIT]]


def send_telegram_message(text: str, chat_id: Optional[str] = None) -> Dict:
    results = []
    for chunk in split_telegram_text(telegram_plain_text(text)):
        results.append(
            telegram_api(
                "sendMessage",
                {
                    "chat_id": chat_id or TELEGRAM_CHAT_ID,
                    "text": chunk,
                    "disable_web_page_preview": True,
                },
            )
        )

    return {"ok": all(result.get("ok") for result in results), "parts": len(results)}


def get_updates(offset: Optional[int]) -> List[Dict]:
    payload = {
        "timeout": TELEGRAM_LONG_POLL_TIMEOUT,
        "allowed_updates": ["message"],
    }
    if offset is not None:
        payload["offset"] = offset

    return telegram_api("getUpdates", payload).get("result", [])


def is_authorized_chat(chat_id: int) -> bool:
    return str(chat_id) == str(TELEGRAM_CHAT_ID)


def help_message() -> str:
    return (
        "<b>Telegram News Bot</b>\n"
        "Commands:\n"
        "/digest - Generate and send the full legal news digest now\n"
        "/morningdigest - Generate the 8 AM source group now\n"
        "/nightdigest - Generate the 8 PM source group now\n"
        "/status - Check whether the bot is running\n"
        "/help - Show commands\n"
        "/telegramnewsstart - Start this news bot"
    )


def status_message() -> str:
    return (
        "<b>Status</b>\n"
        "Interactive polling is running.\n"
        f"Model: {html.escape(OPENROUTER_MODEL)}\n"
        "Schedule: 8:00 AM morning digest, 8:00 PM night digest\n"
        f"Morning sections: {len(MORNING_SOURCE_KEYS)}\n"
        f"Night sections: {len(NIGHT_SOURCE_KEYS)}\n"
        f"Items per section: {ITEMS_PER_SECTION}"
    )


def handle_message(message: Dict) -> None:
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()

    if chat_id is None or not text:
        return

    if not is_authorized_chat(chat_id):
        send_telegram_message("This bot is private.", str(chat_id))
        return

    command = text.split()[0].split("@")[0].lower()
    log_event(f"Received command {command} from chat {chat_id}")

    if command in ("/start", "/telegramnewsstart", "/help"):
        send_telegram_message(help_message(), str(chat_id))
        log_event("Sent help response")
        return

    if command == "/status":
        send_telegram_message(status_message(), str(chat_id))
        log_event("Sent status response")
        return

    if command == "/digest":
        send_telegram_message("Generating today's full digest now. This can take a minute.", str(chat_id))
        log_event("Started digest generation")
        try:
            validate_environment()
            for message_text in build_digest_messages("full"):
                send_telegram_message(message_text, str(chat_id))
            log_event("Digest sent successfully")
        except Exception as exc:
            send_telegram_message(f"Digest failed: {str(exc)}", str(chat_id))
            log_event(f"Digest failed: {exc}")
        return

    if command in ("/morningdigest", "/nightdigest"):
        slot = "morning" if command == "/morningdigest" else "night"
        send_telegram_message(f"Generating today's {slot} digest now. This can take a minute.", str(chat_id))
        log_event(f"Started {slot} digest generation")
        try:
            validate_environment()
            for message_text in build_digest_messages(slot):
                send_telegram_message(message_text, str(chat_id))
            log_event(f"{slot_label(slot)} digest sent successfully")
        except Exception as exc:
            send_telegram_message(f"Digest failed: {str(exc)}", str(chat_id))
            log_event(f"Digest failed: {exc}")
        return

    send_telegram_message("Unknown command. Send /telegramnewsstart or /help to see available commands.", str(chat_id))
    log_event("Sent unknown-command response")


def run_interactive_bot() -> None:
    validate_telegram_environment()
    offset = None
    log_event("Interactive bot is polling Telegram. Press Ctrl+C to stop.")

    while True:
        try:
            updates = get_updates(offset)
            for update in updates:
                offset = update["update_id"] + 1
                message = update.get("message")
                if message:
                    handle_message(message)
        except KeyboardInterrupt:
            log_event("Interactive bot stopped.")
            return
        except Exception as exc:
            log_event(f"Polling error: {exc}")
            time.sleep(POLL_INTERVAL)


def send_daily_digest(slot: str = "full") -> None:
    validate_environment()
    resolved_slot = normalize_digest_slot(slot)
    log_event(f"Scheduled digest slot: {resolved_slot}")
    messages = build_digest_messages(resolved_slot)

    for index, message in enumerate(messages, start=1):
        log_event(f"Sending Telegram message {index}/{len(messages)}")
        send_telegram_message(message)
        log_event(f"Sent Telegram message {index}/{len(messages)}")

    print(f"Sent {len(messages)} Telegram messages successfully.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Telegram legal news digest bot")
    parser.add_argument(
        "--listen",
        action="store_true",
        help="Run as an interactive Telegram bot using long polling.",
    )
    parser.add_argument(
        "--slot",
        choices=("auto", "full", "morning", "night"),
        default="full",
        help="Digest source group to send. Use auto for scheduled 8 AM/8 PM runs.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.listen:
        run_interactive_bot()
    else:
        send_daily_digest(args.slot)


if __name__ == "__main__":
    main()
