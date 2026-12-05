# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
import asyncio
import logging
import os
import re
import time
from typing import Union
import yt_dlp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from py_yt import VideosSearch as _DirectSearch, Playlist
import aiohttp

import config

LOGGER = logging.getLogger(__name__)

def time_to_seconds(time):
    return sum(int(x) * 60 ** i for i, x in enumerate(reversed(str(time).split(":"))))


_ID_IN_LINK = re.compile(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})")


def extract_id(link: str):
    link = (link or "").strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", link):
        return link
    found = _ID_IN_LINK.search(link)
    return found.group(1) if found else None


def _clock(seconds: int) -> str:
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def _duration_seconds(value) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


_RETRY_STATUS = (429, 500, 502, 503, 504)


async def app_search(query: str, limit: int = 10) -> list:
    """Search YouTube from this bot's own server first, and use the API search only as a backup.

    Keeping searches here means the API server only talks to YouTube for downloads,
    so its IP sends far fewer requests and is much less likely to get bot-checked."""
    try:
        found = await asyncio.wait_for(_direct_search(query, limit), timeout=15)
        if found:
            return found
    except Exception as error:
        LOGGER.warning("Direct search failed, using the API: %s", error)
    return await _api_search(query, limit)


async def _direct_search(query: str, limit: int) -> list:
    data = await _DirectSearch(query, limit=limit).next()
    results = []
    for track in (data or {}).get("result") or []:
        vidid = extract_id(str(track.get("id") or ""))
        if not vidid:
            continue
        thumbs = track.get("thumbnails") or [{}]
        results.append(
            {
                "id": vidid,
                "title": track.get("title") or "Unknown",
                "duration": track.get("duration") or None,
                "link": f"https://www.youtube.com/watch?v={vidid}",
                "thumbnails": [{"url": (thumbs[0].get("url") or f"https://i.ytimg.com/vi/{vidid}/hqdefault.jpg").split("?")[0]}],
                "channel": {"name": (track.get("channel") or {}).get("name") or "YouTube"},
            }
        )
    return results


async def _api_search(query: str, limit: int = 10) -> list:
    """Search YouTube through the Shubh Music API (no key needed for search).

    A short hiccup (timeout, 429, 5xx) is retried twice before giving up."""
    data, last_error = None, None
    for attempt in range(3):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{config.APP_API_URL}/search",
                    params={"q": query, "limit": str(limit)},
                    timeout=aiohttp.ClientTimeout(total=25),
                ) as resp:
                    if resp.status in _RETRY_STATUS:
                        raise aiohttp.ClientResponseError(resp.request_info, resp.history, status=resp.status)
                    resp.raise_for_status()
                    data = await resp.json()
            break
        except aiohttp.ClientResponseError as error:
            last_error = error
            if error.status not in _RETRY_STATUS:
                raise
        except (aiohttp.ClientError, asyncio.TimeoutError) as error:
            last_error = error
        await asyncio.sleep(0.6 * (attempt + 1))
    if data is None:
        raise last_error or RuntimeError("search failed")
    results = []
    for track in data.get("results") or []:
        vidid = extract_id(track.get("id") or "")
        if not vidid:
            continue
        seconds = _duration_seconds(track.get("duration"))
        results.append(
            {
                "id": vidid,
                "title": track.get("title") or "Unknown",
                "duration": _clock(seconds) if seconds else None,
                "link": f"https://www.youtube.com/watch?v={vidid}",
                "thumbnails": [{"url": track.get("thumbnail") or f"https://i.ytimg.com/vi/{vidid}/hqdefault.jpg"}],
                "channel": {"name": track.get("artist") or "YouTube"},
            }
        )
    return results


MAX_PLAY_SECONDS = 3600   # same as the API's MAX_DURATION_SEC


def _duration_seconds_of(item) -> int:
    total = 0
    for part in str(item.get("duration") or "0").split(":"):
        try:
            total = total * 60 + int(part)
        except ValueError:
            return 0
    return total


FAIL_REASON: dict = {}   # video id -> why the API refused it, shown to the listener


def fail_message(vidid: str, default: str) -> str:
    reason = FAIL_REASON.pop(vidid, "")
    if reason == "too_long":
        return "That video is too long to play (the limit is 60 minutes). Please pick a single song."
    if reason == "unavailable":
        return "That video is private, removed or blocked, so I cannot play it. Please try another song."
    if reason == "botcheck":
        return "YouTube is blocking the music server for a moment. Please try again in a few minutes."
    if reason == "limit":
        return "The music service has reached its daily limit. Please try again later."
    return default


class VideosSearch:
    """API search first. Direct links that the API cannot match use py_yt."""

    def __init__(self, query: str, limit: int = 1):
        self.query, self.limit = query, limit

    async def next(self):
        vidid = extract_id(self.query) if "://" in self.query else None
        try:
            if vidid:
                matches = [r for r in await app_search(vidid, 10) if r["id"] == vidid]
            else:
                matches = await app_search(self.query, max(self.limit, 5) if self.limit == 1 else self.limit)
                if self.limit == 1:
                    # a typed song name should land on a song the API can download, not a 3 hour mix
                    playable = [m for m in matches if _duration_seconds_of(m) <= MAX_PLAY_SECONDS]
                    matches = playable or matches
            if matches:
                return {"result": matches[: self.limit]}
        except Exception as error:
            LOGGER.warning("API search failed: %s", error)
        return await _DirectSearch(self.query, limit=self.limit).next()


DOWNLOAD_DIR = "downloads"
KEEP_FILES_SECONDS = 6 * 3600   # downloaded songs are reused for a while, then deleted
_file_locks: dict = {}
_warned_no_key = False


def _clean_old_files():
    now = time.time()
    try:
        for name in os.listdir(DOWNLOAD_DIR):
            if not name.startswith("api_"):
                continue
            path = os.path.join(DOWNLOAD_DIR, name)
            if now - os.path.getmtime(path) > KEEP_FILES_SECONDS:
                os.remove(path)
    except Exception:
        pass


async def app_file(link: str, video: bool = False):
    """Download a song (or video) from the API once and return the local file path.

    The API counts 1 song per download, so the file is saved and reused instead of
    letting ffmpeg fetch the link again on every seek. Returns None on failure."""
    global _warned_no_key
    vidid = extract_id(link)
    if not vidid:
        return None
    if not config.API_KEY:
        if not _warned_no_key:
            LOGGER.error("API_KEY is not set. Add your key from %s/ui/ to the bot's env.", config.APP_API_URL)
            _warned_no_key = True
        return None
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    kind = "video" if video else "audio"
    path = os.path.join(DOWNLOAD_DIR, f"api_{kind}_{vidid}.{'mp4' if video else 'm4a'}")
    async with _file_locks.setdefault(path, asyncio.Lock()):
        if os.path.exists(path) and os.path.getsize(path) > 0:
            os.utime(path, None)
            return path
        _clean_old_files()
        part = path + ".part"
        try:
            for attempt in range(3):
                retry = False
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"{config.APP_API_URL}/download",
                        params={"url": vidid, "type": kind},
                        headers={"X-API-Key": config.API_KEY},   # header, so the key never shows in a URL
                        timeout=aiohttp.ClientTimeout(total=900, sock_read=180),
                    ) as resp:
                        if resp.status != 200:
                            try:
                                reason = (await resp.json()).get("detail", "unknown")
                            except Exception:
                                reason = "unknown"
                            LOGGER.error("API download of %s failed: HTTP %s (%s)", vidid, resp.status, reason)
                            FAIL_REASON[vidid] = {413: "too_long", 404: "unavailable", 402: "limit"}.get(resp.status, "")
                            if "bot-check" in str(reason).lower() or "bot check" in str(reason).lower():
                                FAIL_REASON[vidid] = "botcheck"
                            if resp.status not in _RETRY_STATUS or attempt == 2 or "bot-check" in str(reason).lower() or "bot check" in str(reason).lower():
                                return None   # a YouTube bot check does not clear in a few seconds
                            retry = True   # temporary problem on the API side: try again
                        else:
                            with open(part, "wb") as handle:
                                async for chunk in resp.content.iter_chunked(131072):
                                    handle.write(chunk)
                if not retry:
                    break
                await asyncio.sleep(2 * (attempt + 1))
            if not os.path.exists(part) or os.path.getsize(part) == 0:
                if os.path.exists(part):
                    os.remove(part)
                return None
            os.replace(part, path)
            return path
        except Exception as error:
            LOGGER.error("API download of %s failed: %s", vidid, error)
            if os.path.exists(part):
                os.remove(part)
            return None


async def download_song(link: str):
    return await app_file(link, video=False)


async def download_video(link: str):
    return await app_file(link, video=True)


class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.status = "https://www.youtube.com/oembed?url="
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

    async def exists(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message_1: Message) -> Union[str, None]:
        messages = [message_1]
        if message_1.reply_to_message:
            messages.append(message_1.reply_to_message)
        for message in messages:
            if message.entities:
                for entity in message.entities:
                    if entity.type == MessageEntityType.URL:
                        text = message.text or message.caption
                        return text[entity.offset: entity.offset + entity.length]
            elif message.caption_entities:
                for entity in message.caption_entities:
                    if entity.type == MessageEntityType.TEXT_LINK:
                        return entity.url
        return None

    async def details(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
            vidid = result["id"]
            duration_sec = int(time_to_seconds(duration_min)) if duration_min else 0
        return title, duration_min, duration_sec, thumbnail, vidid

    async def title(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["title"]

    async def duration(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["duration"]

    async def thumbnail(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["thumbnails"][0]["url"].split("?")[0]

    async def video(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        try:
            downloaded_file = await app_file(link, video=True)
            if downloaded_file:
                return 1, downloaded_file
            return 0, "Video download failed"
        except Exception as e:
            return 0, f"Video download error: {e}"

    async def playlist(self, link, limit, user_id, videoid: Union[bool, str] = None):
        if videoid:
            link = self.listbase + link
        if "&" in link:
            link = link.split("&")[0]
        try:
            plist = await Playlist.get(link)
        except Exception:
            return []
        videos = plist.get("videos") or []
        ids = []
        for data in videos[:limit]:
            if not data:
                continue
            vid = data.get("id")
            if not vid:
                continue
            ids.append(vid)
        return ids

    async def track(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            vidid = result["id"]
            yturl = result["link"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
        track_details = {
            "title": title,
            "link": yturl,
            "vidid": vidid,
            "duration_min": duration_min,
            "thumb": thumbnail,
        }
        return track_details, vidid

    async def formats(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        ytdl_opts = {"quiet": True}
        ydl = yt_dlp.YoutubeDL(ytdl_opts)
        with ydl:
            formats_available = []
            r = ydl.extract_info(link, download=False)
            for format in r["formats"]:
                try:
                    if "dash" not in str(format["format"]).lower():
                        formats_available.append(
                            {
                                "format": format["format"],
                                "filesize": format.get("filesize"),
                                "format_id": format["format_id"],
                                "ext": format["ext"],
                                "format_note": format["format_note"],
                                "yturl": link,
                            }
                        )
                except Exception:
                    continue
        return formats_available, link

    async def slider(self, link: str, query_type: int, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        a = VideosSearch(link, limit=10)
        result = (await a.next()).get("result")
        title = result[query_type]["title"]
        duration_min = result[query_type]["duration"]
        vidid = result[query_type]["id"]
        thumbnail = result[query_type]["thumbnails"][0]["url"].split("?")[0]
        return title, duration_min, thumbnail, vidid

    async def download(
        self,
        link: str,
        mystic,
        video: Union[bool, str] = None,
        videoid: Union[bool, str] = None,
        songaudio: Union[bool, str] = None,
        songvideo: Union[bool, str] = None,
        format_id: Union[bool, str] = None,
        title: Union[bool, str] = None,
    ) -> str:
        if videoid:
            link = self.base + link
        file_path = await app_file(link, video=bool(video))
        if not file_path:
            # callers catch this and show "could not play"; never hand them an empty path
            raise RuntimeError("The music API could not provide this song")
        return file_path, True


YouTube = YouTubeAPI()
