# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
"""Autoplay for voice chats.

The "category" is the artist of the song a listener chose, or the words they
typed (for example "sad songs"). Autoplay searches that category and picks a
different song from it. Re-uploads, remixes, slowed and lyric versions of a song
that already played count as the same song and are skipped.
"""

import logging
import random
import re



LOGGER = logging.getLogger(__name__)

_HISTORY_LIMIT = 500
_played: dict = {}    # chat id -> [{"id", "title"}], oldest first
_stations: dict = {}  # chat id -> mood being followed
_picked: dict = {}    # chat id -> ids that autoplay chose itself
_searches: dict = {}  # video id -> the words a listener typed to find it
_artists: dict = {}   # video id -> artist, filled when we look a song up

_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def _video_id(value) -> str:
    return value if value and _VIDEO_ID.fullmatch(str(value)) else ""


def remember_search(vidid: str, words: str):
    """Keeps what was typed, for example "sad songs", as a hint for the mood."""
    if not _video_id(vidid) or not words or "://" in words:
        return
    _searches[vidid] = words[:200]
    while len(_searches) > 2000:
        _searches.pop(next(iter(_searches)))


def remember_played(chat_id: int, vidid: str, title: str = ""):
    key = _video_id(vidid)
    title = (title or "")[:120]
    if not key and not title:
        return
    history = _played.setdefault(chat_id, [])
    for old in history:
        if (key and old["id"] == key) or (not key and old["title"] == title):
            history.remove(old)
            title = title or old["title"]
            break
    history.append({"id": key, "title": title})
    del history[:-_HISTORY_LIMIT]


_NOISE = {
    "official", "video", "audio", "lyrics", "lyric", "lyrical", "full", "song", "songs", "hd", "4k",
    "remix", "slowed", "reverb", "lofi", "lo", "fi", "cover", "version", "feat", "ft", "from", "movie",
    "bass", "boosted", "8d", "nightcore", "instrumental", "karaoke", "mashup", "status", "shorts",
    "reprise", "sped", "up", "music", "new", "latest", "jukebox", "the", "a", "of", "and", "ka", "ki",
    "ke", "hai", "me", "mein", "x", "vs",
}
_BRACKETS = re.compile(r"\(.*?\)|\[.*?\]|\{.*?\}")


def _tokens(title: str) -> frozenset:
    text = _BRACKETS.sub(" ", (title or "").lower())
    words = re.findall(r"[^\W_]+", text)
    return frozenset(w for w in words if w not in _NOISE)


def _base_title(title: str) -> str:
    return " ".join(sorted(_tokens(title)))


def _same_song(a: frozenset, b: frozenset) -> bool:
    if not a or not b:
        return False
    return len(a & b) / min(len(a), len(b)) >= 0.7


def _seconds(clock) -> int:
    try:
        parts = [int(x) for x in str(clock).split(":")]
    except ValueError:
        return 0
    total = 0
    for part in parts:
        total = total * 60 + part
    return total


async def _artist_of(vidid: str, title: str) -> str:
    """Looks up who sang a song; empty when the search cannot tell."""
    from SHUBHMUSIC.platforms.Youtube import app_search

    if vidid in _artists:
        return _artists[vidid]
    try:
        for item in await app_search(title[:200], 8):
            _artists.setdefault(item["id"], (item.get("channel") or {}).get("name") or "")
    except Exception as error:
        LOGGER.warning("Artist lookup failed: %s", error)
    artist = _artists.get(vidid, "")
    if artist.lower() in ("youtube", "unknown"):
        artist = ""
    return artist


async def fetch_autoplay_tracks(chat_id: int, seed_title: str, seed_vidid: str = None) -> list:
    """Different songs from the same category, in the order to try them."""
    from SHUBHMUSIC.platforms.Youtube import app_search

    vidid = _video_id(seed_vidid)
    picked = _picked.setdefault(chat_id, set())
    if vidid and vidid not in picked:
        _stations[chat_id] = vidid   # a listener chose this song: follow its category
    anchor = _stations.get(chat_id) or vidid

    typed = _searches.get(anchor, "")
    artist = await _artist_of(anchor, seed_title) if anchor else ""
    queries = []
    if artist:
        queries += [f"{artist} songs", f"{artist} best songs", f"{artist} hit songs"]
    if typed:
        queries += [typed if "song" in typed.lower() else f"{typed} songs"]
    if not queries:
        words = " ".join(sorted(_tokens(seed_title))) or seed_title
        queries = [f"{words} similar songs"] if words else []

    history = _played.get(chat_id, [])
    seen_ids = {h["id"] for h in history if h["id"]} | {vidid}
    seen_songs = [_tokens(h["title"]) for h in history if h["title"]] + [_tokens(seed_title)]

    pool, pool_tokens = [], []
    for query in queries:
        try:
            results = await app_search(query[:200], 25)
        except Exception as error:
            LOGGER.warning("Autoplay search failed: %s", error)
            continue
        for item in results:
            found = item["id"]
            _artists.setdefault(found, (item.get("channel") or {}).get("name") or "")
            tokens = _tokens(item["title"])
            if found in seen_ids:
                continue
            if any(_same_song(tokens, old) for old in seen_songs):
                continue
            if any(_same_song(tokens, old) for old in pool_tokens):
                continue
            length = _seconds(item["duration"])
            if length and not 90 <= length <= 600:
                continue   # skips shorts, jukeboxes and hour-long mixes
            pool.append(item)
            pool_tokens.append(tokens)
        if len(pool) >= 8:
            break

    random.shuffle(pool)
    tracks = []
    for item in pool[:6]:
        picked.add(item["id"])
        tracks.append({"vidid": item["id"], "title": item["title"], "duration_min": item["duration"] or "Live"})
    return tracks
