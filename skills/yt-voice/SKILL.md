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
python3 voice.py say "Сәлем, достар!" --out hello.mp3
python3 voice.py say --file script.txt --out vo.mp3 --voice 1 --speed 1.1
python3 voice.py save recording.m4a --to 9.6 --text "the exact words up to there"
```

A new cloud session needs `setup` again: about 10 GB. The saved voice does not need saving again,
because it lives in the private repo that `yt-memory` uses. Get that repo in place first.

## Which voice

| | the user's own (`--voice me`) | stock (`--voice 0` to `5`) |
| --- | --- | --- |
| engine | OmniVoice | Piper |
| monetised video, ad, client work | **no**, the model is CC BY-NC 4.0 | yes, with credit to ISSAI KazakhTTS (CC BY 4.0) |
| time | about 3 to 4 times the length of the audio | faster than real time |

With a voice saved, `say` uses it unless told otherwise. If the audio is for a video that earns
money, say so before you make it, and offer a stock voice or the user recording it themselves.

## Saving a voice

Only the user's own voice, or that of someone who has agreed to it. If it is anyone else's, or a
public figure's, do not save it.

1. Give the user a short text to read, 30 seconds or so, in the tone of their videos. A quiet room and
   no music; a phone is fine. Knowing the text matters: the engine needs the exact words.
2. Run `save` with only the file. It lists the pauses to cut at. Pick one near 10 seconds.
3. Work out which words fall before the cut, and check it by transcribing that part on this machine. A
   word too many in `--text` leaks into everything the voice says later.
4. Make a short sample, send it, and ask if it sounds like them. You cannot judge that for them.

## Before you voice a script

- For the user's voice, write numbers, `%` and currency in words; the tool refuses them otherwise. The
  stock voices read them correctly.
- Write Latin names the way they should sound: "Ютуб", not "YouTube".
- A blank line makes a longer pause.
- For a long script, do the first two sentences, let the user listen, then do the rest.

## The gate

Nothing here publishes. When a voiced video goes out, remind the user of the credit or the licence
that `say` printed, and that YouTube asks for a disclosure when realistic audio is synthetic.
