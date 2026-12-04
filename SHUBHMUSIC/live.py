# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
"""Live Telegram UI: one font everywhere and button colours that keep moving.

Everything the bot sends goes through Client.invoke, so styling it there covers
every plugin without touching their keyboards one by one.
"""
import asyncio
import os
import time

from pyrogram import raw, utils
from pyrogram.errors import FloodWait, MessageNotModified, RPCError
from pyrogram.types import InlineKeyboardMarkup

from SHUBHMUSIC.logging import LOGGER
from SHUBHMUSIC.style import style_message

INTERVAL = 10
# Each button walks green -> red -> blue and starts over.
ORDER = ("bg_success", "bg_danger", "bg_primary")
# The player rotates for as long as its song is on. Other menus rotate for a
# limited time, otherwise Telegram starts refusing the bot's edits.
MENU_SECONDS = max(0, int(os.getenv("COLOR_ROTATE_MINUTES", "5") or 5)) * 60
MAX_MENUS = 100
EDITS_PER_SECOND = 10

_TEXT_REQUESTS = (
    raw.functions.messages.SendMessage,
    raw.functions.messages.SendMedia,
    raw.functions.messages.EditMessage,
)


def paint(markup, step: int):
    """Colour every inline button, shifted along by `step`."""
    position = 0
    for row in markup.rows:
        for button in row.buttons:
            icon = button.style.icon if button.style else None
            button.style = raw.types.KeyboardButtonStyle(
                icon=icon, **{ORDER[(position + step) % len(ORDER)]: True}
            )
            position += 1
    return markup


def _chat_id(peer):
    if isinstance(peer, (raw.types.InputPeerChannel, raw.types.InputPeerChannelFromMessage)):
        return utils.get_channel_id(peer.channel_id)
    if isinstance(peer, raw.types.InputPeerChat):
        return -peer.chat_id
    if isinstance(peer, (raw.types.InputPeerUser, raw.types.InputPeerUserFromMessage)):
        return peer.user_id
    return None


def _sent_id(result):
    if isinstance(result, raw.types.UpdateShortSentMessage):
        return result.id
    for update in getattr(result, "updates", None) or []:
        if isinstance(update, (raw.types.UpdateNewMessage, raw.types.UpdateNewChannelMessage)):
            return update.message.id
    return None


def find_player(chat_id, message_id):
    """The music chat whose now-playing card is this message, if any."""
    from SHUBHMUSIC.misc import db

    for music_chat, queue in list(db.items()):
        card = queue[0].get("mystic") if queue else None
        if card and card.id == message_id and card.chat.id == chat_id:
            return music_chat
    return None


async def player_keyboard(music_chat):
    """Fresh player buttons with the current progress bar."""
    from strings import get_string
    from SHUBHMUSIC.misc import db
    from SHUBHMUSIC.utils.database import get_lang
    from SHUBHMUSIC.utils.formatters import seconds_to_min
    from SHUBHMUSIC.utils.inline.play import stream_markup_timer

    queue = db.get(music_chat)
    if not queue or not queue[0].get("seconds"):
        return None  # live streams have no progress bar
    try:
        strings = get_string(await get_lang(music_chat))
    except Exception:
        strings = get_string("en")
    played = seconds_to_min(queue[0].get("played", 0))
    return InlineKeyboardMarkup(
        stream_markup_timer(strings, music_chat, played, queue[0]["dur"])
    )


class Card:
    def __init__(self, chat_id, peer, message_id, markup, step, now):
        self.chat_id = chat_id
        self.peer = peer
        self.message_id = message_id
        self.markup = markup
        self.step = step
        self.due = now + INTERVAL
        self.expires = now + MENU_SECONDS


class LiveUI:
    def __init__(self, client):
        self.client = client
        self.send = client.invoke
        self.cards = {}
        self.wait_until = {}  # chats where Telegram asked us to slow down
        self.task = None
        self.running = set()

    async def invoke(self, query, *args, **kwargs):
        try:
            self.style_text(query)
        except Exception as error:
            LOGGER(__name__).warning("Could not style a message: %s", type(error).__name__)

        editing = isinstance(query, raw.functions.messages.EditMessage)
        markup = getattr(query, "reply_markup", None)
        inline = isinstance(markup, raw.types.ReplyInlineMarkup)
        chat_id = _chat_id(getattr(query, "peer", None))
        step = 0
        if editing:
            # Whatever this edit does, the old keyboard must not come back.
            old = self.cards.pop((chat_id, query.id), None)
            step = old.step + 1 if old else 0
        if inline:
            paint(markup, step)

        result = await self.send(query, *args, **kwargs)

        if inline and chat_id is not None:
            message_id = query.id if editing else _sent_id(result)
            if message_id:
                self.watch(Card(chat_id, query.peer, message_id, markup, step, time.time()))
        return result

    def style_text(self, query):
        if isinstance(query, _TEXT_REQUESTS):
            if query.message:
                query.message, query.entities = style_message(query.message, query.entities)
        elif isinstance(query, raw.functions.messages.SendMultiMedia):
            for item in query.multi_media:
                if item.message:
                    item.message, item.entities = style_message(item.message, item.entities)
        elif isinstance(query, raw.functions.messages.SetBotCallbackAnswer):
            if query.message:
                query.message, _ = style_message(query.message, None)

    def watch(self, card):
        # One moving menu per chat, plus the player.
        for key, other in list(self.cards.items()):
            if other.chat_id == card.chat_id and find_player(*key) is None:
                del self.cards[key]
        self.cards[(card.chat_id, card.message_id)] = card
        while len(self.cards) > MAX_MENUS:
            del self.cards[next(iter(self.cards))]
        if self.task is None or self.task.done():
            self.task = asyncio.get_running_loop().create_task(self.run())

    async def run(self):
        while True:
            await asyncio.sleep(1)
            self.tick(time.time())

    def tick(self, now):
        due = sorted(
            (card.due, key) for key, card in self.cards.items()
            if card.due <= now and self.wait_until.get(card.chat_id, 0) <= now
        )
        for _, key in due[:EDITS_PER_SECOND]:
            card = self.cards[key]
            card.due = now + INTERVAL
            task = asyncio.get_running_loop().create_task(self.rotate(key, card, now))
            self.running.add(task)
            task.add_done_callback(self.running.discard)

    async def rotate(self, key, card, now):
        try:
            music_chat = find_player(*key)
            if music_chat is None and now > card.expires:
                self.cards.pop(key, None)
                return
            markup = card.markup
            if music_chat is not None:
                keyboard = await player_keyboard(music_chat)
                if keyboard:
                    markup = await keyboard.write(self.client)
            if self.cards.get(key) is not card:
                return  # a newer keyboard replaced this one while we waited
            card.step += 1
            card.markup = paint(markup, card.step)
            await self.send(
                raw.functions.messages.EditMessage(
                    peer=card.peer, id=card.message_id, reply_markup=card.markup
                ),
                sleep_threshold=0,
            )
        except FloodWait as wait:
            self.wait_until[card.chat_id] = time.time() + wait.value + INTERVAL
        except MessageNotModified:
            pass
        except RPCError:
            # Deleted message, lost rights and so on: stop touching it.
            if self.cards.get(key) is card:
                del self.cards[key]
        except (OSError, asyncio.TimeoutError):
            pass  # network hiccup, try again next round
        except Exception as error:
            LOGGER(__name__).warning("Button colour update stopped: %s", type(error).__name__)
            if self.cards.get(key) is card:
                del self.cards[key]


def install(client) -> LiveUI:
    live = LiveUI(client)
    client.invoke = live.invoke
    client.live_ui = live
    return live
