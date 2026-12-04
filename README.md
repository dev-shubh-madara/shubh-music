# Shubh Music

A simple Telegram voice chat music bot. It plays songs and videos in group and channel voice chats, and gets every song through the Shubh Music API.

No extra stuff, just music.

## What it does

- `/play` and `/vplay` for audio and video, by song name or YouTube link
- Queue, pause, resume, skip, stop, loop, shuffle, seek and speed
- Autoplay keeps the music going when the queue ends
- Channel play, live streams and song download with `/song`
- Admin and auth user controls, plus sudo tools for the owner

Open `/help` in the bot's DM to see every command.

## What you need

1. A bot token from [@BotFather](https://t.me/BotFather)
2. `API_ID` and `API_HASH` from [my.telegram.org](https://my.telegram.org)
3. A Pyrogram v2 string session for the assistant account
4. A MongoDB connection string
5. A Shubh Music API key. Sign up at https://ytmusicapi.up.railway.app/ui/ and copy your key from the dashboard. There is a free plan.

## Deploy on Railway

1. Fork this repo and create a new Railway project from it.
2. Add the variables from `sample.env` in the Variables tab.
3. Deploy. The start command is `bash start` and ffmpeg is installed by `railpack.json`.

## Run it yourself

You need Python 3.12 and ffmpeg.

```bash
pip install -r requirements.txt
cp sample.env .env    # fill it in
bash start
```

## Need more?

Want a custom music API or a bot with extra features? Message me on Telegram: [@Demon_x_coder_aura](https://t.me/Demon_x_coder_aura)

Made by [Shubh (Madara)](https://github.com/dev-shubh-madara).
