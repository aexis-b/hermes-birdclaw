---
name: x-bookmarks-native
description: Install and use the Hermes Birdclaw plugin for local-first X bookmarks inside Hermes.
---

# X Bookmarks Native

Use this when the user wants a Hermes-native workflow for X/Twitter bookmarks without paying for the X API.

## What this plugin does

- checks whether `bird` and `birdclaw` are installed
- syncs bookmarks into `~/.birdclaw/exports/hermes/`
- builds a searchable SQLite index
- exports to JSON, JSONL, or CSV

## Install

```bash
hermes plugins install bkwebster/hermes-birdclaw --enable
```

## Verify

Ask Hermes to call:

- `hermes_birdclaw_status`
- `hermes_birdclaw_sync`
- `hermes_birdclaw_search`

## Expected local outputs

```text
~/.birdclaw/exports/hermes/bookmarks.latest.json
~/.birdclaw/exports/hermes/bookmarks.latest.jsonl
~/.birdclaw/exports/hermes/bookmarks.latest.sqlite3
```

## Pitfalls

- `bird` auth must work first (`bird check`)
- `birdclaw` is optional here, not mandatory
- this plugin is local-first; it depends on local cookie-backed access, not the official X API
