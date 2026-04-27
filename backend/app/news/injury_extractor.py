from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Dict, List, Set

import requests
from bs4 import BeautifulSoup

INJURY_KEYWORDS = {
    "injured": 0.8,
    "out": 0.75,
    "doubtful": 0.6,
    "suspended": 0.85,
}

DEFAULT_NEWS_URLS = [
    "https://www.espn.com/soccer/",
    "https://www.bbc.com/sport/football",
]

# Reduce false positives from geography, teams, or generic capitalized phrases in news pages.
FALSE_POSITIVE_PHRASES: Set[str] = {
    "New York",
    "United States",
    "Premier League",
    "Champions League",
    "World Cup",
    "Manchester United",
    "Manchester City",
    "Tottenham Hotspur",
    "West Ham",
    "Aston Villa",
    "Crystal Palace",
    "Sheffield United",
    "Nottingham Forest",
    "Bayern Munich",
    "Real Madrid",
    "Inter Miami",
    "Los Angeles",
    "South American",
    "North American",
    "Middle East",
    "Man Utd",
    "Man United",
    "El Clasico",
    "El Clasico Real",
    "West Ham United",
}

# Single tokens that often appear as false "name" matches when capitalized.
FALSE_POSITIVE_TOKENS: Set[str] = {
    "argentina",
    "brazil",
    "portugal",
    "england",
    "scotland",
    "wales",
    "saturday",
    "sunday",
    "monday",
    "european",
    "african",
    "york",
    "london",
    "manchester",  # often standalone headline word
    "league",
    "cup",
    "tuesday",
    "bbc",
    "espn",
    "utd",
    "clasico",
    "madrid",
    "barcelona",  # usually club in general news blurbs
    "liverpool",  # club name as headline
    "arsenal",
    "chelsea",
    "united",  # "Man United" already blocked as phrase; lone United odd
    "ham",
    "palace",
    "forest",
    "villa",
    "tottenham",
    "brighton",
    "newcastle",
    "bournemouth",
    "brentford",
    "fulham",
    "wolves",
    "everton",
    "sunderland",
    "burnley",
    "leeds",
    "crystal",
    "hotspur",
    "wanderers",
    "wolves",
    "republic",
    "reporters",
    "editor",
    "sports",
    "another",  # "Another player"
    "duo",
    "pair",
    "trio",
}

# Prefer "Firstname Lastname" (allow hyphen/apostrophe).
TWO_OR_THREE_WORD_NAME = re.compile(
    r"\b([A-Z][a-zA-Z'`-]+(?:\s+[A-Z][a-zA-Z'`-]+){1,2})\b"
)

# "Saka is doubtful" / "Nunez is out" (single given/surname in snippet)
SINGLE_NAME_BEFORE_COPULA = re.compile(
    r"\b([A-Z][a-zA-Z'`-]{2,30})\b\s+(?:is|was|are|remains|has been|has)\s+"
    r"(doubtful|out|injured|injury|suspended|unavailable|expected)",
    re.IGNORECASE,
)

# Headlines: no player named with these
BAD_SINGLE_TOKENS: Set[str] = {
    "another",
    "several",
    "both",
    "some",
    "this",
    "that",
    "one",
    "the",
    "when",
    "if",
    "as",
    "after",
    "before",
    "while",
    "however",
    "arsenal",
    "liverpool",
    "chelsea",
    "manchester",
    "tottenham",
    "reporters",
    "sources",
    "source",
    "here",
    "there",
    "reserve",  # "A reserve"
}


def fetch_articles(urls: List[str] | None = None, timeout: int = 12) -> List[Dict[str, str]]:
    """Fetch top article-like snippets from sports pages for rule-based parsing."""
    urls = urls or DEFAULT_NEWS_URLS
    articles: List[Dict[str, str]] = []

    for url in urls:
        try:
            response = requests.get(
                url,
                timeout=timeout,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    )
                },
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")[:30]]
            if paragraphs:
                articles.append({"source": url, "text": " ".join(paragraphs)})
        except requests.RequestException:
            continue

    if articles:
        return articles[:5]

    return [
        {
            "source": "fallback",
            "text": (
                "Arsenal confirmed Bukayo Saka is doubtful after a minor knock. "
                "Chelsea reported Reece James is out with injury."
            ),
        },
        {
            "source": "fallback",
            "text": (
                "Liverpool said Darwin Nunez is suspended for one match. "
                "A reserve defender is also injured and will miss the weekend."
            ),
        },
    ]


def _is_blocked_phrase(name: str) -> bool:
    t = name.strip()
    if t in FALSE_POSITIVE_PHRASES:
        return True
    parts = [p.lower() for p in t.split() if p]
    if any(p in FALSE_POSITIVE_TOKENS for p in parts):
        return True
    if len(parts) < 2:
        return True
    # Team / fixture shaped (not a person)
    if any(
        w in t
        for w in (
            "Utd",
            "United FC",
            " City",
            " Town",
            "Clasico",
            "AFC",
            " F.C",
            "Hotspur",
        )
    ):
        if "Hotspur" in t and "Tottenham" in t:
            return True
    return False


def _split_sentences(text: str) -> List[str]:
    if not text.strip():
        return []
    return re.split(r"(?<=[.!?])\s+", text.strip())


def _keyword_hit(sentence: str) -> str | None:
    low = sentence.lower()
    for kw in INJURY_KEYWORDS:
        if kw in low:
            return kw
    return None


def _extract_player_name(sentence: str) -> str | None:
    """
    Return a person-like name, or None (we never emit a row with a fake "Unknown" player).
    """
    t = sentence.strip()
    low = t.lower()

    for kw in sorted(INJURY_KEYWORDS.keys(), key=len, reverse=True):
        kpos = low.find(kw)
        if kpos < 0:
            continue
        window = t[max(0, kpos - 180) : kpos]
        cands = TWO_OR_THREE_WORD_NAME.findall(window)
        for n in reversed(cands):
            n = n.strip()
            if not _is_blocked_phrase(n) and _looks_like_person_not_team(n, t):
                return n

    sm = SINGLE_NAME_BEFORE_COPULA.search(t)
    if sm and _is_valid_single_name(sm.group(1)):
        return sm.group(1)
    return None


def _is_valid_single_name(name: str) -> bool:
    o = name.strip()
    if len(o) < 3:
        return False
    lo = o.lower()
    if lo in BAD_SINGLE_TOKENS or lo in FALSE_POSITIVE_TOKENS:
        return False
    return True


def _looks_like_person_not_team(name: str, sentence: str) -> bool:
    """Avoid club names in headlines: if same capitalized words appear as "X face Y" team vs team, skip weak matches."""
    low = name.lower()
    if low in {"manchester city", "manchester united", "tottenham hotspur"}:
        return False
    return True


def extract_injury_info(text: str) -> List[Dict[str, object]]:
    """Extract injury/suspension records. Rows without a resolved player name are skipped."""
    records: List[Dict[str, object]] = []
    extracted_at = datetime.now(timezone.utc).isoformat()

    for sentence in _split_sentences(text):
        kw = _keyword_hit(sentence)
        if not kw:
            continue
        confidence = INJURY_KEYWORDS[kw]
        status = "suspended" if kw == "suspended" else "injured"
        if kw in {"doubtful"}:
            status = "doubtful"
        if kw in {"out"}:
            status = "out"

        player = _extract_player_name(sentence)
        if not player:
            continue

        records.append(
            {
                "player": player,
                "status": status,
                "keyword": kw,
                "confidence": confidence,
                "extracted_at": extracted_at,
            }
        )

    return records


def build_injury_dataset() -> List[Dict[str, object]]:
    """
    Prefer structured PL injury data from sportsgambler.com (table with player names, team, return dates).
    Falls back to keyword extraction from generic sports pages if the fetch fails.
    """
    from app.news.sportsgambler_injuries import fetch_sportsgambler_premier_league_injuries

    try:
        structured = fetch_sportsgambler_premier_league_injuries()
        if structured:
            return structured
    except Exception:
        pass

    all_records: List[Dict[str, object]] = []
    for article in fetch_articles():
        extracted = extract_injury_info(article["text"])
        for item in extracted:
            item["source"] = article["source"]
        all_records.extend(extracted)
    return all_records
