---
name: yt-voice
description: >-
  Kazakh speech from text, in a stock voice or in the user's own saved voice.
  Use for "voice this over", "read this in Kazakh", "save my voice", "use my
  voice", "дыбыстап бер", "қазақша аудио", "даусымды сақта", "менің даусыммен".
---

# yt-voice

Text in, Kazakh audio out. It runs on this machine, and no recording goes to a speech service.

```bash
python3 voice.py setup                                    # once per machine
python3 voice.py save recording.m4a
python3 voice.py say "Сәлем, достар!" --out hello.mp3
python3 voice.py say --file script.txt --out vo.mp3 --voice 1 --speed 1.1
```

A new cloud session needs `setup` again: it downloads several GB. The saved voice does not need saving
again, because it lives in the private repo that `yt-memory` uses. Get that repo in place first.

## Saving a voice

Ask for 30 to 60 seconds of the user talking normally in Kazakh, in a quiet room, with no music. A
phone recording is fine. `save` takes any audio or video file.

Only the user's own voice, or that of someone who has agreed to it. If it is anyone else's, or a
public figure's, do not save it.

## Before you voice a script

- Read it once for what a voice trips on. Numbers and `%` are read correctly. Write Latin names the
  way they should sound: "Ютуб", not "YouTube".
- A blank line makes a longer pause.
- For a long script, do the first two sentences, let the user listen, then do the rest.

## What it will not do

It copies the tone of a voice, not its rhythm or accent. Do not call the result identical to the user,
and do not judge how close it is for them: send the file and let them listen.

## The gate

Nothing here publishes. When a voiced video goes out, credit **ISSAI KazakhTTS (CC BY 4.0)** in its
description, and tell the user YouTube asks for a disclosure when realistic audio is synthetic.
