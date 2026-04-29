from pathlib import Path

from . import schemas, tools

_TOOLS = (
    ("hermes_birdclaw_status", schemas.HERMES_BIRDCLAW_STATUS, tools.handle_status, "🪶"),
    ("hermes_birdclaw_sync", schemas.HERMES_BIRDCLAW_SYNC, tools.handle_sync, "🔄"),
    ("hermes_birdclaw_search", schemas.HERMES_BIRDCLAW_SEARCH, tools.handle_search, "🔎"),
    ("hermes_birdclaw_export", schemas.HERMES_BIRDCLAW_EXPORT, tools.handle_export, "📦"),
)


def register(ctx) -> None:
    for name, schema, handler, emoji in _TOOLS:
        ctx.register_tool(
            name=name,
            toolset="x_bookmarks",
            schema=schema,
            handler=handler,
            emoji=emoji,
        )
    ctx.register_skill(
        "x-bookmarks-native",
        Path(__file__).parent / "skills" / "x-bookmarks-native" / "SKILL.md",
        "Install and use the Hermes Birdclaw plugin for local-first X bookmarks.",
    )
