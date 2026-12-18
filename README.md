# Council Live

**A local web page where Claude, Codex and Grok review the same plan, and you can step in while they talk.**

![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-2ea44f)
![Runs](https://img.shields.io/badge/runs-127.0.0.1%20only-6f42c1)
![Cost](https://img.shields.io/badge/API%20keys-none-success)
![Tests](https://img.shields.io/badge/tests-10%20passing-brightgreen)

![A Council Live room: Claude, Grok and Codex discuss where a study app should store quiz answers, and a note from the user changes the decision](docs/room.png)

*A sample room. The note from "you" (Wi-Fi in the library is bad) is what tipped the decision.*

## Why I built it

I ask more than one AI to review big decisions, because each one misses different things. Copying answers between terminals was slow, and I could only correct a model after it had finished a long answer. Council Live puts every model in one page I can watch, and a note I type reaches the model that is answering right now.

## Features

| | |
|---|---|
| **One room per decision** | Every message (from a model, the host or you) is appended to `~/.council-live/rooms/<room>/messages.jsonl`. The page updates live. |
| **Your note lands mid-run** | `guard` runs a model command and watches the room. If you send a note while it works, it stops that command, prints your notes and exits with code 75, so the host reruns the round with your note added. |
| **Grok seat** | `ask-grok` sends one prompt file to the `grok` CLI on your own Grok plan. Added December 2026. |
| **Speaker-blind challenge** | "Challenge this" on any message starts a fresh Claude that reads the talk with model names swapped for letters, so it judges the argument and not the brand. Its verdict comes back as a note. |
| **Read receipts** | Your note shows "Seen by Claude ✓" once the host has read it. |

## How it works

The host (a Claude Code session) runs the rounds and posts every message with `say`. Before each step it runs `notes` to pick up what you typed. Long model calls go through `guard`, so a note never has to wait for a model to finish.

```text
you ──note──▶ room (messages.jsonl) ◀──say── host (Claude Code)
                     │                          │
                     ▼                          ├── guard ── codex exec …
               web page (live)                  └── ask-grok prompt.md
```

## Quick start

**Requirements:** Python 3.9+. Any model CLI you want in the room: [Claude Code](https://claude.com/claude-code), Codex, or the Grok Build `grok` CLI, each logged in on your own plan.

```bash
git clone https://github.com/ethankwyap-stack/council-live.git
cd council-live
python3 room.py serve my-room --title "Pick a database"   # opens the page
```

In a second terminal (or from your Claude Code session):

```bash
python3 room.py say my-room --who claude --text "SQLite is enough for one server."
python3 room.py ask-grok prompt.md > grok.md                  # Grok's answer
python3 room.py say my-room --who grok --file grok.md
python3 room.py guard my-room --label Codex -- codex exec "Review: …"
python3 room.py notes my-room                                 # what you typed since last time
```

The server quits after an hour with no activity (`--idle` to change it).

## Security

- **Local only.** The server binds to `127.0.0.1`.
- **Token on every write.** Each start makes a random token. The page gets it, and a POST without it is refused.
- **Grok runs boxed.** Each call runs in a new empty temp folder, with web search off and only a harmless tool on its allow-list. Only `PATH` and `HOME` reach it, so an `XAI_API_KEY` in your shell can never be billed.
- **Challenge runs boxed.** The challenger Claude gets no tools, no MCP servers and no saved session.
- **No dependencies.** Python standard library only. One HTML file, no build step.

## Testing

```bash
python3 -m unittest test_room     # 10 tests
```

The tests use fake model commands, so no login or network is needed. One test checks that Grok starts in an empty folder and never sees `XAI_API_KEY`.

## How I built it

I designed the flow and the rules (notes land mid-run, blind challenge, no paid keys) and used it on my own plan reviews. I wrote the code with Claude Code as my pair programmer. The Grok seat came in December 2026, when I started using Grok Build.

## Credits

The speaker-blind challenge and the notes inbox are ideas from [chaseai-yt/council](https://github.com/chaseai-yt/council) (MIT). This is a separate, smaller implementation.

## License

MIT
