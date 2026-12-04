# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
# -----------------------------------------------
# 🔸 SIMPLE MUSIC Project
# 🔹 Developed & Maintained by: Simple Boy (https://github.com/Simple-Boy-1k)
# 📅 Copyright © 2026 – All Rights Reserved
#
# 📖 License:
# This source code is open for educational and non-commercial use ONLY.
# You are required to retain this credit in all copies or substantial portions of this file.
# Commercial use, redistribution, or removal of this notice is strictly prohibited
# without prior written permission from the author.
#
# ❤️ Made with dedication and love by Simple_Boy_1k
# -----------------------------------------------
import asyncio
import hashlib
import logging
import os
import re
from io import BytesIO

import aiohttp
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from SHUBHMUSIC.platforms.Youtube import VideosSearch

LOGGER = logging.getLogger(__name__)

CACHE_DIR = "cache"
ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets", "thumb")
TEMPLATE = os.path.join(ASSETS, "template.png")
TITLE_FONT = os.path.join(ASSETS, "Damion-Regular.ttf")
HINDI_FONT = os.path.join(ASSETS, "NotoDevanagari.ttf")
TIME_FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "assets", "font.ttf")

# Positions measured on the 1672x941 template.
COVER_BOX = (656, 115, 1017, 458)
COVER_RADIUS = 27
TITLE_CENTER = (836, 562)
TITLE_MAX_WIDTH = 880
DURATION_RIGHT = (1309, 849)

WHITE = (255, 255, 255, 255)
PURPLE = (190, 82, 255, 255)

_NOISE = re.compile(
    r"[\(\[\{][^\)\]\}]*[\)\]\}]|\b(official(\s+(music\s+)?(video|audio))?|full(\s+(video|audio))?\s+song|full\s+(video|audio)|(video|audio)\s+song|lyrical|lyrics|hd|4k)\b",
    re.IGNORECASE,
)


def clean_title(title: str) -> str:
    """Keep the song name and drop channel tags such as '| Official Video'."""
    main = re.split(r"\s*(?:\||｜| - | – | — )\s*", (title or "").strip())[0]
    main = " ".join(_NOISE.sub(" ", main).split()).strip(" -:|")
    return main or "Now Playing"


def _title_font_path(text: str) -> str:
    return HINDI_FONT if re.search(r"[\u0900-\u097F]", text) else TITLE_FONT


def _fit_title(draw: ImageDraw.ImageDraw, text: str):
    path = _title_font_path(text)
    for size in range(150, 69, -4):
        font = ImageFont.truetype(path, size)
        if draw.textlength(text, font=font) <= TITLE_MAX_WIDTH:
            return text, font
    while len(text) > 4 and draw.textlength(text + "…", font=font) > TITLE_MAX_WIDTH:
        text = text[:-1]
    return text.rstrip() + "…", font


def _heart(draw, x, y, size):
    import math

    points = []
    for step in range(0, 101):
        t = step / 100 * 2 * math.pi
        px = 16 * math.sin(t) ** 3
        py = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        points.append((x + px * size / 32, y + py * size / 32))
    draw.line(points, fill=PURPLE, width=5, joint="curve")


def _draw_title(card: Image.Image, title: str) -> None:
    layer = Image.new("RGBA", card.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    text, font = _fit_title(draw, clean_title(title))
    width = draw.textlength(text, font=font)
    x, y = TITLE_CENTER[0] - (width + 90) / 2, TITLE_CENTER[1]

    first, space, rest = text.partition(" ")
    draw.text((x, y), first, font=font, fill=WHITE, anchor="lm")
    if rest:
        offset = draw.textlength(first + space, font=font)
        draw.text((x + offset, y), rest, font=font, fill=PURPLE, anchor="lm")
    _heart(draw, x + width + 55, y - 8, 70)
    left, right = x + width * 0.55, x + width + 40
    draw.line([(left, y + 66), ((left + right) / 2, y + 58), (right, y + 54)], fill=PURPLE, width=5, joint="curve")

    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    shadow.paste((20, 0, 35, 230), mask=layer.getchannel("A"))
    card.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    card.alpha_composite(layer)


def render_card(cover: Image.Image, title: str, duration: str) -> Image.Image:
    """Place the live cover, song name and length on the template."""
    card = Image.open(TEMPLATE).convert("RGBA")
    size = (COVER_BOX[2] - COVER_BOX[0], COVER_BOX[3] - COVER_BOX[1])
    art = ImageOps.fit(cover.convert("RGBA"), size, Image.LANCZOS)
    mask = Image.new("L", (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *mask.size), COVER_RADIUS * 4, fill=255)
    card.paste(art, COVER_BOX[:2], mask.resize(size, Image.LANCZOS))

    _draw_title(card, title)

    draw = ImageDraw.Draw(card)
    draw.text(DURATION_RIGHT, duration, font=ImageFont.truetype(TIME_FONT, 26), fill=WHITE, anchor="rm")
    return card.convert("RGB")


def _format_duration(value) -> str:
    if not value or str(value).strip().lower().startswith("live"):
        return "LIVE"
    parts = str(value).split(":")
    if len(parts) == 2 and parts[0].isdigit():
        return f"{int(parts[0]):02d}:{parts[1]}"
    return str(value)


async def _download_cover(session, urls):
    for url in urls:
        if not url or not url.startswith("http"):
            continue
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                if resp.status == 200:
                    image = Image.open(BytesIO(await resp.read()))
                    image.load()
                    return image
        except Exception as error:
            LOGGER.warning("Cover download failed: %s", error)
    return None


def _note_cover() -> Image.Image:
    """Middle picture for audio that has no artwork of its own."""
    art = Image.new("RGBA", (600, 600), (28, 8, 46, 255))
    draw = ImageDraw.Draw(art)
    draw.ellipse((150, 370, 270, 460), fill=PURPLE)
    draw.ellipse((350, 330, 470, 420), fill=PURPLE)
    draw.line([(255, 415), (255, 170)], fill=PURPLE, width=30)
    draw.line([(455, 375), (455, 130)], fill=PURPLE, width=30)
    draw.polygon([(240, 150), (470, 105), (470, 185), (240, 230)], fill=PURPLE)
    return art


async def _save_card(cover, title: str, duration: str, path: str) -> str:
    def build():
        render_card(cover, title, duration).save(path, quality=93)

    await asyncio.to_thread(build)
    return path


async def make_card(title: str, duration=None) -> str:
    """Card with the song name for Telegram files, SoundCloud and direct links."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    title = title or "Now Playing"
    length = _format_duration(duration)
    key = hashlib.sha1(f"{title}|{length}".encode()).hexdigest()[:16]
    path = os.path.join(CACHE_DIR, f"local_{key}_shubh.jpg")
    if os.path.exists(path):
        return path
    return await _save_card(_note_cover(), title, length, path)


async def get_thumb(videoid: str, title: str = None, duration: str = None) -> str:
    """Card for a YouTube song. Title and duration are used if the lookup fails."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(CACHE_DIR, f"{videoid}_shubh.jpg")
    if os.path.exists(cache_path):
        return cache_path

    try:
        listed = ""
        try:
            results = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
            data = (await results.next())["result"][0]
            title = data.get("title") or title
            duration = data.get("duration") or duration
            listed = (data.get("thumbnails") or [{}])[-1].get("url", "").split("?")[0]
        except Exception as error:
            LOGGER.warning("Song details failed for %s: %s", videoid, error)
        async with aiohttp.ClientSession() as session:
            cover = await _download_cover(
                session,
                [
                    f"https://i.ytimg.com/vi/{videoid}/maxresdefault.jpg",
                    f"https://i.ytimg.com/vi/{videoid}/hqdefault.jpg",
                    listed,
                ],
            )
        if cover is None:
            return await make_card(title, duration)
        return await _save_card(cover, title or "Now Playing", _format_duration(duration), cache_path)
    except Exception as error:
        LOGGER.warning("Thumbnail failed for %s: %s", videoid, error)
        return await make_card(title, duration)


async def queue_card(item: dict) -> str:
    """Card for an entry in the play queue."""
    if "index_" in item["file"]:
        return await make_card("Live Stream", "LIVE")
    if item["vidid"] in ("telegram", "soundcloud"):
        return await make_card(item["title"].title(), item["dur"])
    return await get_thumb(item["vidid"], item["title"], item["dur"])
