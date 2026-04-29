HERMES_BIRDCLAW_STATUS = {
    "name": "hermes_birdclaw_status",
    "description": "Check whether birdclaw, bird, local bookmark exports, and the Hermes search index are installed and usable.",
    "parameters": {"type": "object", "properties": {}, "required": []},
}

HERMES_BIRDCLAW_SYNC = {
    "name": "hermes_birdclaw_sync",
    "description": "Sync X bookmarks into a Hermes-managed local export and searchable SQLite index. Uses birdclaw when available, then normalizes data into Hermes export files.",
    "parameters": {
        "type": "object",
        "properties": {
            "mode": {
                "type": "string",
                "enum": ["auto", "birdclaw", "bird"],
                "description": "auto tries birdclaw first then bird; birdclaw forces birdclaw; bird forces direct bird export.",
            },
            "all_pages": {"type": "boolean", "description": "Fetch all retrievable bookmark pages."},
            "max_pages": {"type": "integer", "description": "Maximum number of pages when all_pages=true."},
            "count": {"type": "integer", "description": "Single-page fetch size when all_pages=false."},
        },
        "required": [],
    },
}

HERMES_BIRDCLAW_SEARCH = {
    "name": "hermes_birdclaw_search",
    "description": "Search the Hermes-managed local bookmark index by text, author handle, or URL fragments.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query text."},
            "limit": {"type": "integer", "description": "Maximum number of results to return."},
        },
        "required": ["query"],
    },
}

HERMES_BIRDCLAW_EXPORT = {
    "name": "hermes_birdclaw_export",
    "description": "Export the latest Hermes bookmark index to JSON, JSONL, or CSV.",
    "parameters": {
        "type": "object",
        "properties": {
            "format": {"type": "string", "enum": ["json", "jsonl", "csv"], "description": "Export format."},
            "output_path": {"type": "string", "description": "Optional destination path. Defaults inside ~/.birdclaw/exports/hermes/."},
        },
        "required": [],
    },
}
