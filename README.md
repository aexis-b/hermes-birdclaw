# hermes-birdclaw

Hermes-native local X bookmarks plugin — a pragmatic port of the Birdclaw idea into the Hermes plugin/skill system.

It gives Hermes four native tools:

- `hermes_birdclaw_status`
- `hermes_birdclaw_sync`
- `hermes_birdclaw_search`
- `hermes_birdclaw_export`

And one bundled skill:

- `hermes-birdclaw:x-bookmarks-native`

## What this is

This is **not** a straight code fork of [birdclaw](https://github.com/steipete/birdclaw). It's a Hermes plugin that:

1. uses `birdclaw` when available to refresh bookmark state,
2. uses `bird` to export bookmark JSON directly,
3. normalizes that data into a Hermes-managed local export,
4. builds a searchable SQLite index Hermes can query locally.

That makes it easier to install into Hermes with `hermes plugins install`, easier to share, and easier to extend with Hermes-native skills and tools.

## Why this shape

Birdclaw already solved the local-first bookmark/data direction well. Hermes already solved plugin distribution, tool surfacing, and skill packaging well. This repo joins those instead of pretending they are the same product.

## Install

```bash
hermes plugins install bkwebster/hermes-birdclaw --enable
```

Or locally during development:

```bash
mkdir -p ~/.hermes/plugins
ln -sfn /absolute/path/to/hermes-birdclaw ~/.hermes/plugins/hermes-birdclaw
hermes plugins enable hermes-birdclaw
```

## Requirements

- Hermes Agent with plugin support
- `bird` on PATH
- optional: `birdclaw` on PATH
- valid X/Twitter cookies configured for `bird`

Check your setup:

```bash
bird check
birdclaw --version
```

## Usage inside Hermes

Ask Hermes to:

- "check my bookmark sync status"
- "sync my X bookmarks locally"
- "search my bookmarks for posts about design systems"
- "export my bookmarks to csv"

Or load the bundled skill:

```text
skill_view(name='hermes-birdclaw:x-bookmarks-native')
```

## Files produced

The plugin writes local artifacts here:

```text
~/.birdclaw/exports/hermes/
├── bookmarks.latest.json
├── bookmarks.latest.jsonl
├── bookmarks.latest.sqlite3
├── bookmarks-<timestamp>.json
└── bookmarks-<timestamp>.jsonl
```

## Open-source / license position

The upstream `birdclaw` repository is MIT licensed. That means you can adapt, modify, publish, and sublicense derivative work as long as the copyright and license notice are preserved.

This repo is MIT licensed too. See `THIRD_PARTY_NOTICES.md` for attribution and release notes.

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```
