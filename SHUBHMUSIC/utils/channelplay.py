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
from SHUBHMUSIC import app
from SHUBHMUSIC.utils.database import get_cmode

async def get_channeplayCB(_, command, CallbackQuery):
    if command == "c":
        chat_id = await get_cmode(CallbackQuery.message.chat.id)
        if chat_id is None:
            try:
                return await CallbackQuery.answer(_["setting_7"], show_alert=True)
            except:
                return
        try:
            channel = (await app.get_chat(chat_id)).title
        except:
            try:
                return await CallbackQuery.answer(_["cplay_4"], show_alert=True)
            except:
                return
    else:
        chat_id = CallbackQuery.message.chat.id
        channel = None
    return chat_id, channel
