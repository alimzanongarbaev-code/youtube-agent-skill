---
name: yt-higgsfield
description: >-
  Generate the pictures and clips for a YouTube video with Higgsfield -
  thumbnail images, B-roll shots off a script, vertical shots and covers for
  Shorts - with the credit cost shown before anything is spent. Use for
  "make the thumbnail", "generate b-roll", "make a clip for this beat",
  "animate this photo", "use Higgsfield", "превью жаса", "видео жаса",
  "сурет жаса", "сделай превью", "сгенерируй видео".
---

# yt-higgsfield

The other skills write. This one makes the picture, and it is the only one in the pack that
**spends money**: Higgsfield generations cost credits. So the order is fixed - brief, cost, yes,
generate - and the yes comes from the user, never from you.

Reply in the language the user writes in.

## Connect first

Use whichever of these is there, in this order.

1. **The Higgsfield connector.** Look for Higgsfield tools in this session. If they are there, read
   their own descriptions for names and parameters, and use those. Do not call a tool name you
   remember from somewhere else.
2. **The CLI**, if `higgsfield` is installed and `higgsfield account status` answers.
3. **Neither.** Say so, give the steps below, and still hand back the finished brief and prompts so
   the user can paste them into higgsfield.ai. Never describe an image that was not made.

To connect: https://claude.ai/customize/connectors, add a custom connector with the address
`https://mcp.higgsfield.ai/mcp`, sign in with a Higgsfield account. For the CLI:
`npm install -g @higgsfield/cli`, then the user runs `higgsfield auth login` themselves. If a
command answers `No workspace selected`, run `higgsfield workspace list` and let the user pick,
because that is whose credits get spent. Never ask for a password or a key in the chat.

## Before you write

1. Read `~/.claude/youtube/voice.md` if it exists, for the format, the look of the channel and what
   the user will not claim.
2. Get the thing the picture is for: the title, the script, or the beat. No topic, no picture - ask.
3. Never invent a number, a result or a source, and that includes inside the picture: no made-up
   dashboards, screenshots, earnings or before-and-afters.

## The cost gate

Every time, before the first generation and again before any batch that was not in the last yes:

- the balance, and the estimate for this exact job: `higgsfield account status`, then
  `higgsfield generate cost ...` with the same flags as the `create` that follows. On the
  connector, use its own balance and cost tools if it has them.
- how many generations that is, and the total
- one line: **"This costs about N credits. Generate?"**

If you cannot get an estimate, say that instead of guessing one. A yes covers the batch you
described and nothing after it: a retry, a second variant or a longer clip is a new question.
Local files are uploaded to Higgsfield as soon as they are passed to a command, `cost` included, so
name the file you are about to send first.

**Draft cheap, finish once.** Settle the idea in words, then one low-resolution draft, then one
final. Ten finals to choose from is how a month of credits goes in an evening.

## Thumbnail

1. Title and words come from `/yt-package`. Run `../yt-package/title.py` on the pairing if it has
   not been run. It only compares Latin letters, so for a Kazakh or Russian title check by eye that
   the thumbnail does not repeat it.
2. Write the prompt in this order: one subject, large; the expression or action; the one prop that
   explains the promise; a plain high-contrast background; where the empty space for the words is;
   `no text, no letters, no watermark`. 16:9.
3. **Generate it without the words.** Add the three words afterwards in an editor. Words
   in an editor can be fixed for free; words baked into the image cost another generation. If the
   user insists on baked text, check every letter, above all ә, ғ, қ, ң, ө, ұ, ү, һ, і.
4. Look at the result at about 120 pixels wide before you show it. If the subject does not read at
   that size, say so.

## B-roll from a script

1. Take the `[ON SCREEN: ...]` marks from `/yt-script`. Sort them into three piles: **film it**,
   **screen-record it**, **generate it**. Anything the video claims as proof goes in the first two.
   Generated B-roll is for mood, metaphor and things nobody can film.
2. Show the shot list as a table before any cost: timecode, the line being said, the shot, seconds,
   which pile. Keep the generate pile to the five shots that matter most.
3. One prompt per shot: subject, one action, one camera move, light, lens feel. One action. Two in
   one clip is where hands and faces fall apart.
4. Four to six seconds each, 16:9, no speech. For shots that must match, make one still first, get
   it approved, and animate that.

## Shorts

`/yt-shorts` picks the moment. Here: 9:16, the subject in the middle third, nothing important in the
bottom quarter or down the right edge, because the Shorts buttons sit on top of it. The first frame
has to work as a still.

## CLI shape

```bash
higgsfield account status
higgsfield generate cost   auto --type image --prompt "..." --aspect_ratio 16:9
higgsfield generate create auto --type image --prompt "..." --aspect_ratio 16:9 --wait
higgsfield generate create auto --type video --prompt "..." --start-image ./still.png --wait --wait-timeout 20m
```

`auto` lets Higgsfield pick the model. The catalogue changes, so if the user names a model,
find its id with `higgsfield model list` and its flags with `higgsfield model get <id>`. Do not
write either from memory.

## What it will not do

- **Someone else's face or voice.** The user's own, or a person who has agreed. Not a public figure
  on a thumbnail for a video they are not in.
- **Fake footage of a real event**, or a generated result shown as a real one.
- **Skip the label.** Realistic generated footage has to be declared: tell the user to answer yes to
  "Altered content" in YouTube Studio when they upload.
- **Free.** If the user wants to spend nothing, say Higgsfield is the wrong tool and stop at the
  brief and prompts, which work in any generator.

## What to hand back

The link or file for each result, the prompt that made it, the model, the credits it actually used
if the tool reports them, and what is wrong with it if something is. Links can expire, so tell the
user to download what they keep.

## The gate

Nothing here publishes. This skill makes the picture and you publish. Every output ends in a block
the user copies, and the last line of every run is the question: **ship it, or change it?**
