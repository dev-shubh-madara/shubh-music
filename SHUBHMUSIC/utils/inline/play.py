# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
import math
import re
import time
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from SHUBHMUSIC import app
import config
from SHUBHMUSIC.misc import db
from SHUBHMUSIC.utils.formatters import time_to_seconds


def track_markup(_, videoid, user_id, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
            )
        ],
    ]
    return buttons


# Button colours are added and rotated for every keyboard in SHUBHMUSIC/live.py.
EQUALIZER = ("▁▃▅▇▅", "▃▅▇▅▃", "▅▇▅▃▁", "▇▅▃▁▃", "▅▃▁▃▅", "▃▁▃▅▇")


def _song_link(chat_id):
    """YouTube link of the song on air. Telegram files and others have none."""
    playing = db.get(chat_id)
    videoid = str(playing[0].get("vidid", "")) if playing else ""
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", videoid) and videoid != "soundcloud":
        return f"https://youtu.be/{videoid}"
    return None


def _controls(chat_id):
    def b(text, action, icon):
        return InlineKeyboardButton(
            text=text, callback_data=f"ADMIN {action}|{chat_id}", icon_custom_emoji_id=icon
        )

    rows = [
        [
            b("▷ Resume", "Resume", 5409222721869459068),
            b("❚❚ Pause", "Pause", 5409042015415448331),
        ],
        [
            b("⇥ Skip", "Skip", 5408834199127864608),
            b("■ Stop", "Stop", 5408832111773757273),
        ],
        [b("∞ Autoplay", "Autoplay", 6271653280187684816)],
    ]
    link = _song_link(chat_id)
    if link:
        rows.append([InlineKeyboardButton(text="⧉ Copy Song Link", copy_text=link)])
    rows.append(
        [
            InlineKeyboardButton(text="Website", url=config.WEBSITE_URL or config.SUPPORT_CHANNEL),
            InlineKeyboardButton(text="Support", url=config.SUPPORT_CHAT),
        ]
    )
    rows.append([InlineKeyboardButton(text="✕ Close", callback_data="close")])
    return rows


def stream_markup_timer(_, chat_id, played, dur, frame=None):
    frame = int(time.time() // 10) if frame is None else frame
    total = time_to_seconds(dur) or 1
    filled = max(0, min(11, math.floor(time_to_seconds(played) / total * 12)))
    bar = "━" * filled + "◆" + "─" * (11 - filled)
    wave = EQUALIZER[frame % len(EQUALIZER)]
    live = InlineKeyboardButton(text=f"{wave}  Live  {wave[::-1]}", callback_data="GetTimer")
    timer = InlineKeyboardButton(text=f"{played} {bar} {dur}", callback_data="GetTimer")
    return [[live], [timer]] + _controls(chat_id)


def stream_markup(_, chat_id):
    return _controls(chat_id)


def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"SHUBHPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"SHUBHPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
            ),
        ],
    ]
    return buttons


def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_3"],
                callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
            ),
        ],
    ]
    return buttons


def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = f"{query[:20]}"
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
        [
            InlineKeyboardButton(
                text="◁",
                callback_data=f"slider B|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {query}|{user_id}",
            ),
            InlineKeyboardButton(
                text="▷",
                callback_data=f"slider F|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
        ],
    ]
    return buttons
