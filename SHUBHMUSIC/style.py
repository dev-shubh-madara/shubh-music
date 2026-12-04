# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
"""Luxury text styling for the whole bot."""
import os
import re
import unicodedata

from pyrogram import types

_SMALL = dict(zip("ᴀʙᴄᴅᴇꜰғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ", "abcdeffghijklmnopqrstuvwyz"))
_LOOKALIKE = {"ᴧ": "a", "є": "e", "σ": "o", "η": "n", "ϻ": "m", "υ": "u", "ʌ": "a", "ᴩ": "p"}


def plain(text: str) -> str:
    """Turn small caps and math alphabets back into normal letters."""
    out = []
    for ch in text:
        if ch in _SMALL:
            out.append(_SMALL[ch])
        elif ch in _LOOKALIKE:
            out.append(_LOOKALIKE[ch])
        elif "\U0001D400" <= ch <= "\U0001D7FF":
            out.append(unicodedata.normalize("NFKC", ch))
        else:
            out.append(ch)
    return "".join(out)


_CAPS = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴩǫʀsᴛᴜᴠᴡxʏᴢ"


def lux(text: str) -> str:
    """Small caps, the one font used for buttons and messages."""
    out = []
    for ch in plain(text):
        if ch.isascii() and ch.isalpha():
            out.append(_CAPS[ord(ch.lower()) - ord("a")])
        else:
            out.append(ch)
    return "".join(out)


# Text that stops working, or can no longer be copied, if its letters change.
_KEEP_TEXT = re.compile(
    r"(?:https?|tg)://\S+|www\.\S+"
    r"|\S+\.(?:com|org|net|in|io|me|be|app|dev|py|txt|json)\b\S*"
    r"|[\w.+-]+@[\w-]+\.\w+|@\w+|(?<![\w/])/[A-Za-z]\w*|#\w+"
    r"|[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+"
    r"|(?<!\S)(?=\S*[A-Za-z])(?=\S*\d)\S{8,}"
    r"|(?<!\S)(?=\S*[A-Za-z])\S{25,}"
)
_KEEP_ENTITIES = (
    "Code", "Pre", "Url", "Email", "Mention", "Hashtag", "Cashtag",
    "BotCommand", "Phone", "BankCard", "MentionName",
)


def style_message(text: str, entities=None):
    """Apply the font to outgoing text and keep bold, links and so on in place.

    Telegram counts entity positions in UTF-16 units, so they are recalculated
    in case a fancy two-unit letter turns into a one-unit small cap.
    """
    kept_units = []
    for entity in entities or []:
        if type(entity).__name__.endswith(tuple("MessageEntity" + n for n in _KEEP_ENTITIES)):
            kept_units.append((entity.offset, entity.offset + entity.length))
    kept_chars = set()
    for match in _KEEP_TEXT.finditer(text):
        kept_chars.update(range(*match.span()))

    out, moved = [], {0: 0}
    old = new = 0
    for index, ch in enumerate(text):
        keep = index in kept_chars or any(a <= old < b for a, b in kept_units)
        styled = ch if keep else lux(ch)
        out.append(styled)
        old += len(ch.encode("utf-16-le")) // 2
        new += len(styled.encode("utf-16-le")) // 2
        moved[old] = new

    for entity in entities or []:
        start, end = entity.offset, entity.offset + entity.length
        if start in moved and end in moved:
            entity.offset, entity.length = moved[start], moved[end] - moved[start]
    return "".join(out), entities


_DECOR = "⌯˹˼๏•✙✧▣"


def button_label(text: str) -> str:
    label = " ".join(plain(text).strip(_DECOR + " ️").split())
    if not label or label.startswith("@"):
        return label or text
    if label == label.lower() or label == label.upper():
        label = label.title()
    return lux(label)


def install_button_style() -> None:
    """Style every inline button in one place, including plugin buttons."""
    cls = types.InlineKeyboardButton
    if getattr(cls, "_lux_installed", False):
        return
    original = cls.__init__
    # Custom emoji icons only work when the bot owner's account is allowed to use them.
    premium = os.getenv("PREMIUM_EMOJI", "false").lower() == "true"

    def __init__(self, text, *args, **kwargs):
        if not premium:
            kwargs.pop("icon_custom_emoji_id", None)
        original(self, button_label(text), *args, **kwargs)

    cls.__init__ = __init__
    cls._lux_installed = True
