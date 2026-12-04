# ╭───────────────────── ✦ ─────────────────────╮
#        S H U B H    M U S I C
# ╰───────────────────── ✦ ─────────────────────╯
#   ◆ Modified & maintained by : Shubh Kumar Mishra (Madara)
#   ◆ GitHub : https://github.com/dev-shubh-madara
#   ◆ Repo   : https://github.com/dev-shubh-madara/shubh-music-bot
# ───────────────────────────────────────────────
HELP_1 = """<b><u>admin commands :</u></b>

just add <b>c</b> at the beginning of commands to use them for channels.

• /pause : pauses the current playing stream.  
• /resume : resumes the paused stream.  
• /skip : skips the current track and starts the next one.  
• /end or /stop : clears the queue and stops the stream.  
• /player : opens an interactive player panel.  
• /queue : shows the queued tracks.
"""

HELP_2 = """<b><u>auth users :</u></b>

auth users can use admin commands without having admin rights in the chat.

• /auth [username/id] : adds a user to the auth list.  
• /unauth [username/id] : removes a user from the auth list.  
• /authusers : shows the list of authorized users.
"""

HELP_3 = """<b><u>broadcast feature :</u></b> [sudo only]

• /broadcast [message/reply] : sends a broadcast to all served chats.

<b>modes :</b>  
- <b>-pin</b> : pins the message.  
- <b>-pinloud</b> : pins and sends notification.  
- <b>-user</b> : sends to users who started the bot.  
- <b>-assistant</b> : sends from the assistant account.  
- <b>-nobot</b> : disables bot sending.

<b>example :</b>  
<code>/broadcast -user -assistant -pin testing broadcast</code>
"""

HELP_4 = """<b><u>chat blacklist :</u></b> [sudo only]

restrict abusive or spammy chats from using the bot.

• /blacklistchat [id] : blacklists a chat.  
• /whitelistchat [id] : removes a chat from blacklist.  
• /blacklistedchats : shows all blacklisted chats.
"""

HELP_5 = """<b><u>block users :</u></b> [sudo only]

blocked users can’t use bot commands.

• /block [user/reply] : blocks a user.  
• /unblock [user/reply] : unblocks a user.  
• /blockedusers : shows all blocked users.
"""

HELP_6 = """<b><u>channel play :</u></b>

stream audio/video in a channel.

• /cplay : start audio streaming.  
• /cvplay : start video streaming.  
• /cplayforce or /cvplayforce : forces a new stream.  
• /channelplay [username/id] or [disable] : links a channel with a group.
"""

HELP_7 = """<b><u>global ban :</u></b> [sudo only]

• /gban [user/reply] : globally bans a user.  
• /ungban [user/reply] : unbans a globally banned user.  
• /gbannedusers : shows the list of globally banned users.
"""

HELP_8 = """<b><u>loop stream :</u></b>

repeat the current stream.

• /loop [enable/disable] : enables or disables loop.  
• /loop [1–10] : sets loop count.
"""

HELP_9 = """<b><u>maintenance :</u></b> [sudo only]

• /logs : gets bot logs.  
• /logger [enable/disable] : toggles activity logging.  
• /maintenance [enable/disable] : enables or disables maintenance mode.
"""

HELP_10 = """<b><u>ping & stats :</u></b>

• /start : starts the bot.  
• /help : shows the help menu.  
• /ping : shows bot latency and system stats.  
• /stats : shows overall bot statistics.
"""

HELP_11 = """<b><u>play commands :</u></b>

<b>v :</b> video play  
<b>force :</b> force play  

• /play or /vplay : starts audio/video streaming.  
• /playforce or /vplayforce : forces a new stream.
"""

HELP_12 = """<b><u>shuffle queue :</u></b>

• /shuffle : shuffles the queue.  
• /queue : shows the shuffled queue.
"""

HELP_13 = """<b><u>seek stream :</u></b>

• /seek [seconds] : goes forward in the stream.  
• /seekback [seconds] : seeks backward.
"""

HELP_14 = """<b><u>song download :</u></b>

• /song [name/yt url] : downloads a song in mp3 or mp4 format.
"""

HELP_15 = """<b><u>speed commands :</u></b> [admin only]

control the playback speed of the stream.

• /speed or /playback : adjusts audio speed in groups.  
• /cspeed or /cplayback : adjusts audio speed in channels.
"""

HELP_16 = """🔁 <b><u>smart autoplay :</u></b>

<b>what it is :</b>
when the queue ends, the bot keeps the music going on its own with a different song from the same category.

<b>how it works :</b>
the category is the artist of the song you chose, or the words you searched (like "sad songs"). autoplay picks a new song from it. remixes, slowed or lyric uploads of a song that already played are treated as the same song and skipped, and a song is never repeated in the same chat. very short clips and hour long mixes are skipped too.

<b>commands :</b>
• /autoplay — open the panel to turn it on or off

<b>how to use :</b>
turn it on with /autoplay, then play any song. when the queue finishes, the next song starts by itself.

<i>if a song cannot be played, the bot quietly tries the next one.</i>
"""
