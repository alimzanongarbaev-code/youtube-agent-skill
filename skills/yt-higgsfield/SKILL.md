---
name: yt-higgsfield
description: >-
  Make the pictures and clips for a YouTube video for free - thumbnails,
  B-roll shots off a script, vertical shots and covers for Shorts. Paid
  Higgsfield generation only when the user asks for it by name. Use for
  "make the thumbnail", "generate b-roll", "make a clip for this beat",
  "animate this photo", "use Higgsfield", "превью жаса", "видео жаса",
  "сурет жаса", "сделай превью", "сгенерируй видео".
---

# yt-higgsfield

The other skills write. This one makes the picture, and **it is free unless the user says
otherwise**. Higgsfield costs credits, so it is the last route here, not the first: never start it,
suggest upgrading to it, or connect it because a free route came out weaker. Say what the free route
cannot do and stop there.

Reply in the language the user writes in.

## Free routes, in this order

1. **Build it.** For most thumbnails, title cards and simple motion this is the best route: no
   account, no limit, and the lettering is right. Write the frame as an HTML page, one big subject
   (the user's own photo, or a shape drawn in SVG) and the words as real text, then screenshot it.
2. **freellmapi**, when a photographic image or an AI clip is really needed and the user has it
   running. It pools the free tiers of other providers, so it can be slow, refuse, or run out for the
   day. Tell the user that instead of retrying in a loop.
3. **The prompt alone.** Hand back the brief and the prompts for whatever free generator the user
   likes. Never describe an image that was not made.

Every route: no trial that needs a card, no paid plan, and no signing up on the user's behalf.

## Before you write

1. Read `~/.claude/youtube/voice.md` if it exists, for the format, the look of the channel and what
   the user will not claim.
2. Get the thing the picture is for: the title, the script, or the beat. No topic, no picture - ask.
3. Never invent a number, a result or a source, and that includes inside the picture: no made-up
   dashboards, screenshots, earnings or before-and-afters.

## Thumbnail

1. Title and words come from `/yt-package`. Run `../yt-package/title.py` on the pairing if it has
   not been run. It sees through Kazakh noun endings but not verb forms or Russian ones, so check
   those by eye.
2. Write the brief in this order: one subject, large; the expression or action; the one prop that
   explains the promise; a plain high-contrast background; where the empty space for the words is.
   16:9. For a generator, add `no text, no letters, no watermark`.
3. **The words are always real text, never generated.** Build the frame at 1280x720 with the image, if
   there is one, as the background. Use a heavy font that has the user's letters; for Kazakh check
   ә, ғ, қ, ң, ө, ұ, ү, һ, і in the finished picture.
4. Look at the result at about 120 pixels wide before you show it. If the subject does not read at
   that size, say so.

## B-roll from a script

1. Take the `[ON SCREEN: ...]` marks from `/yt-script`. Sort them into three piles: **film it**,
   **screen-record it**, **generate it**. Anything the video claims as proof goes in the first two.
   Generated B-roll is for mood, metaphor and things nobody can film.
2. Show the shot list as a table before making anything: timecode, the line being said, the shot, seconds,
   which pile. Keep the generate pile to the five shots that matter most.
3. One prompt per shot: subject, one action, one camera move, light, lens feel. One action. Two in
   one clip is where hands and faces fall apart.
4. Four to six seconds each, 16:9, no speech. The free way to get motion is a still with a slow push
   in, below. It looks like a moving photo, not like filmed footage, so say so.
5. For real footage nobody can film, point the user to free stock such as Wikimedia Commons, Pexels or
   Pixabay. They check the licence on each file, and credit the author where it asks.

## Shorts

`/yt-shorts` picks the moment. Here: 9:16, the subject in the middle third, nothing important in the
bottom quarter or down the right edge, because the Shorts buttons sit on top of it. The first frame
has to work as a still.

## Commands

Screenshot a page, with whichever Chrome or Chromium is installed:

```bash
google-chrome --headless --no-sandbox --hide-scrollbars --window-size=1280,720 --screenshot=thumb.png thumb.html
```

Five seconds of slow push in on a still:

```bash
ffmpeg -i still.png -vf "scale=3840:-2,zoompan=z='1+0.0006*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=150:s=1920x1080:fps=30,format=yuv420p" -frames:v 150 clip.mp4
```

freellmapi runs on the user's own computer, so `localhost` only answers when Claude runs there too.
The user puts their key in `FREELLMAPI_KEY` themselves; do not ask for it in the chat.

```bash
curl http://localhost:3001/v1/images/generations -H "Authorization: Bearer $FREELLMAPI_KEY" \
  -H "Content-Type: application/json" -d '{"prompt":"...","response_format":"b64_json"}'
curl http://localhost:3001/v1/videos/generations -H "Authorization: Bearer $FREELLMAPI_KEY" \
  -H "Content-Type: application/json" -d '{"model":"auto","prompt":"...","duration":5,"aspect_ratio":"16:9"}' --output clip.mp4
```

Not installed: `claude mcp add --scope user freellmapi -- npx -y freellmapi mcp`, then ask Claude to
set it up. Its paid catalogue feed is optional and not needed.

## Higgsfield, only when asked

"Make a thumbnail" is not asking, and neither is running `/yt-higgsfield`. "Use Higgsfield" or "I will pay for this one" is, and it covers that
job only; the next one is free again.

- **Connect.** Use the Higgsfield tools in the session if there are any, reading their own
  descriptions for names and parameters. Otherwise the user adds `https://mcp.higgsfield.ai/mcp` at
  https://claude.ai/customize/connectors, or installs the CLI (`npm install -g @higgsfield/cli`) and
  runs `higgsfield auth login` themselves. If a command answers `No workspace selected`, run
  `higgsfield workspace list` and let the user pick, because that is whose credits get spent.
- **Cost before every batch.** Show the balance (`higgsfield account status`), the estimate
  (`higgsfield generate cost auto --type image --prompt "..." --aspect_ratio 16:9`), how many
  generations, and ask: **"This costs about N credits. Generate?"** No estimate available: say so, do
  not guess. A retry, a variant or a longer clip is a new question.
- **Then** the same flags with `create` and `--wait`. Take model ids and flags from
  `higgsfield model list` and `higgsfield model get <id>`, not from memory.
- Local files are uploaded as soon as they are passed to a command, `cost` included. Name the file
  first.

## What it will not do

- **Someone else's face or voice.** The user's own, or a person who has agreed. Not a public figure
  on a thumbnail for a video they are not in.
- **Fake footage of a real event**, or a generated result shown as a real one.
- **Skip the label.** Realistic generated footage has to be declared: tell the user to answer yes to
  "Altered content" in YouTube Studio when they upload.
- **Spend quietly.** No credits, card or trial without the user asking for the paid route by name.

## What to hand back

The file or link for each result, which route made it, the prompt if there was one, and what is wrong
with it if something is. If it was the paid route, the credits it used. Links can expire, so tell the
user to download what they keep.

## The gate

Nothing here publishes. This skill makes the picture and you publish. Every output ends in a block
the user copies, and the last line of every run is the question: **ship it, or change it?**
