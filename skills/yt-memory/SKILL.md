---
name: yt-memory
description: >-
  Keep what the user says and how they like things set, across cloud sessions.
  Use for "remember this", "save my settings", "from now on", "what do you
  remember", "forget that", "есіңде сақта", "баптауымды сақта", "ұмыт", or
  whenever the user states a lasting preference.
---

# yt-memory

A cloud container is wiped when it goes idle. What should last goes in the user's **private** repo,
`claude-memory`, cloned next to this project.

```bash
python3 memory.py show
python3 memory.py add "Reply in Kazakh"
python3 memory.py add "The channel is about AI tools" --to notes
python3 memory.py forget 3
python3 memory.py where
```

## At the start of a session

1. `memory.py where`. If it says NOT backed up, get the clone: `claude-memory` under the same GitHub
   owner as this project's `origin`. In a cloud session, attach it with `add_repo` (access `push`)
   and clone it to the folder `where` printed.
2. No such repo? Tell the user, and create it only if they say yes. It must be private: check
   `gh api repos/OWNER/claude-memory --jq .private` prints `true` before the first save.
3. `memory.py show`, then follow what it says.
4. If the store has a `voice.md`, copy it to `~/.claude/youtube/voice.md`, where the other skills
   look for it.

## What to save

- A lasting preference, as soon as it is said, in the user's own words and language. One line each.
- Facts about the channel, the audience and the format go to `--to notes`.
- When a new setting replaces an old one, `forget` the old one. Two that disagree are worse than none.

Say in a few words what was saved. If the tool prints NOT BACKED UP, say that too.

## What never to save

Keys, passwords, tokens, card or ID numbers, and private details about other people. A key belongs in
the cloud environment's settings.
