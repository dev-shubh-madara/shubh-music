# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
# -----------------------------------------------
# 🔸 StrangerMusic Project
# 🔹 Developed & Maintained by: Shashank Shukla (https://github.com/itzshukla)
# 📅 Copyright © 2022 – All Rights Reserved
#
# 📖 License:
# This source code is open for educational and non-commercial use ONLY.
# You are required to retain this credit in all copies or substantial portions of this file.
# Commercial use, redistribution, or removal of this notice is strictly prohibited
# without prior written permission from the author.
#
# ❤️ Made with dedication and love by ItzShukla
# -----------------------------------------------
import asyncio
import importlib
from pyrogram import idle
import config
from config import BANNED_USERS
from SHUBHMUSIC import LOGGER, app, userbot
from SHUBHMUSIC.core.call import SHUBH
from SHUBHMUSIC.misc import sudo
from SHUBHMUSIC.plugins import ALL_MODULES
from SHUBHMUSIC.utils.database import get_banned_users, get_gbanned

async def init():
    if not config.API_KEY:
        LOGGER(__name__).warning(f"API_KEY is not set, songs will not play. Get one at {config.APP_API_URL}/ui/")
    if (
        not config.STRING1
        and not config.STRING2
        and not config.STRING3
        and not config.STRING4
        and not config.STRING5
    ):
        LOGGER(__name__).error("𝐒𝐭𝐫𝐢𝐧𝐠 𝐒𝐞𝐬𝐬𝐢𝐨𝐧 𝐍𝐨𝐭 𝐅𝐢𝐥𝐥𝐞𝐝, 𝐏𝐥𝐞𝐚𝐬𝐞 𝐅𝐢𝐥𝐥 𝐀 𝐏𝐲𝐫𝐨𝐠𝐫𝐚𝐦 𝐒𝐞𝐬𝐬𝐢𝐨𝐧")
        exit()
    await sudo()
    try:
        users = await get_gbanned()
        for user_id in users:
            BANNED_USERS.add(user_id)
        users = await get_banned_users()
        for user_id in users:
            BANNED_USERS.add(user_id)
    except:
        pass
    await app.start()
    for all_module in ALL_MODULES:
        importlib.import_module("SHUBHMUSIC.plugins" + all_module)
    LOGGER("SHUBHMUSIC.plugins").info("All features loaded")
    await userbot.start()
    await SHUBH.start()
    await SHUBH.decorators()
    LOGGER("SHUBHMUSIC").info("Shubh Music is online. Owner: Madara")
    await idle()
    await app.stop()
    await userbot.stop()
    LOGGER("SHUBHMUSIC").info("Shubh Music stopped")


if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(init())