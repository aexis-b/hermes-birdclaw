from __future__ import annotations

import csv
import json
import shutil
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HOME = Path.home()
EXPORT_DIR = HOME / ".birdclaw" / "exports" / "hermes"
LATEST_JSON = EXPORT_DIR / "bookmarks.latest.json"
LATEST_JSONL = EXPORT_DIR / "bookmarks.latest.jsonl"
LATEST_DB = EXPORT_DIR / "bookmarks.latest.sqlite3"
DEFAULT_EXPORT_BASENAME = "bookmarks-export"


def _json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _which(name: str) -> str | None:
    return shutil.which(name)


def _run(command: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(command, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def _sanitize_auth_output(text: str) -> str:
    lines = []
    for line in text.splitlines():
        stripped = line.strip().lower()
        if stripped.startswith("✅ auth_token:") or stripped.startswith("auth_token:"):
            lines.append("✅ auth_token: [redacted]")
        elif stripped.startswith("✅ ct0:") or stripped.startswith("ct0:"):
            lines.append("✅ ct0: [redacted]")
        else:
            lines.append(line)
    return "\n".join(lines)


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _ensure_export_dir() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def _path_status(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": str(path), "exists": False}
    st = path.stat()
    return {
        "path": str(path),
        "exists": True,
        "size": st.st_size,
        "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
    }


def _extract_tweet_candidates(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        tweet_id = node.get("id") or node.get("rest_id") or node.get("tweet_id")
        text = node.get("full_text") or node.get("text") or node.get("note_text")
        legacy = node.get("legacy") if isinstance(node.get("legacy"), dict) else {}
        if not text:
            text = legacy.get("full_text") or legacy.get("text")
        if tweet_id and text:
            found.append(node)
        for value in node.values():
            found.extend(_extract_tweet_candidates(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_extract_tweet_candidates(item))
    return found


def _first(d: dict[str, Any], keys: list[str], default: Any = "") -> Any:
    for key in keys:
        if key in d and d[key] not in (None, ""):
            return d[key]
    return default


def _normalize_tweet(tweet: dict[str, Any]) -> dict[str, Any]:
    author = tweet.get("user") if isinstance(tweet.get("user"), dict) else {}
    legacy = tweet.get("legacy") if isinstance(tweet.get("legacy"), dict) else {}
    entities = tweet.get("entities") if isinstance(tweet.get("entities"), dict) else {}
    urls = entities.get("urls") if isinstance(entities.get("urls"), list) else []
    url_values = []
    for item in urls:
        if isinstance(item, dict):
            for key in ("expanded_url", "url", "display_url"):
                if item.get(key):
                    url_values.append(str(item[key]))
                    break
    text = _first(tweet, ["full_text", "text", "note_text"])
    if not text:
        text = _first(legacy, ["full_text", "text"])
    handle = _first(author, ["screen_name", "username", "handle"])
    if not handle and isinstance(tweet.get("core"), dict):
        user_results = tweet["core"].get("user_results", {})
        if isinstance(user_results, dict):
            result = user_results.get("result", {})
            if isinstance(result, dict):
                legacy_user = result.get("legacy", {})
                if isinstance(legacy_user, dict):
                    handle = _first(legacy_user, ["screen_name"])
    created = _first(tweet, ["created_at"]) or _first(legacy, ["created_at"])
    tweet_id = str(_first(tweet, ["id", "rest_id", "tweet_id"]))
    return {
        "tweet_id": tweet_id,
        "handle": handle,
        "display_name": _first(author, ["name", "display_name"]) or _first(legacy, ["name"]),
        "text": str(text).replace("\r", " ").strip(),
        "created_at": created,
        "url": f"https://x.com/{handle}/status/{tweet_id}" if handle and tweet_id else "",
        "urls": url_values,
        "raw": tweet,
    }


def _normalize_bookmarks(payload: Any) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for tweet in _extract_tweet_candidates(payload):
        normalized = _normalize_tweet(tweet)
        if normalized["tweet_id"] and normalized["tweet_id"] not in seen:
            seen[normalized["tweet_id"]] = normalized
    return list(seen.values())


def _write_json_exports(payload: Any, bookmarks: list[dict[str, Any]]) -> dict[str, str]:
    _ensure_export_dir()
    ts = _timestamp()
    snapshot_json = EXPORT_DIR / f"bookmarks-{ts}.json"
    snapshot_jsonl = EXPORT_DIR / f"bookmarks-{ts}.jsonl"
    snapshot_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    with snapshot_jsonl.open("w", encoding="utf-8") as fh:
        for row in bookmarks:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    LATEST_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    with LATEST_JSONL.open("w", encoding="utf-8") as fh:
        for row in bookmarks:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {
        "snapshot_json": str(snapshot_json),
        "snapshot_jsonl": str(snapshot_jsonl),
        "latest_json": str(LATEST_JSON),
        "latest_jsonl": str(LATEST_JSONL),
    }


def _build_sqlite_index(bookmarks: list[dict[str, Any]]) -> str:
    _ensure_export_dir()
    conn = sqlite3.connect(LATEST_DB)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS bookmarks")
    cur.execute("DROP TABLE IF EXISTS bookmarks_fts")
    cur.execute(
        """
        CREATE TABLE bookmarks (
            tweet_id TEXT PRIMARY KEY,
            handle TEXT,
            display_name TEXT,
            created_at TEXT,
            url TEXT,
            text TEXT,
            urls_json TEXT,
            raw_json TEXT
        )
        """
    )
    cur.executemany(
        "INSERT OR REPLACE INTO bookmarks (tweet_id, handle, display_name, created_at, url, text, urls_json, raw_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                row["tweet_id"],
                row["handle"],
                row["display_name"],
                row["created_at"],
                row["url"],
                row["text"],
                json.dumps(row["urls"], ensure_ascii=False),
                json.dumps(row["raw"], ensure_ascii=False),
            )
            for row in bookmarks
        ],
    )
    try:
        cur.execute(
            'CREATE VIRTUAL TABLE bookmarks_fts USING fts5(tweet_id, handle, display_name, text, url, content="bookmarks", content_rowid="rowid")'
        )
        cur.execute(
            "INSERT INTO bookmarks_fts(rowid, tweet_id, handle, display_name, text, url) SELECT rowid, tweet_id, handle, display_name, text, url FROM bookmarks"
        )
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()
    return str(LATEST_DB)


def _birdclaw_sync(mode: str, all_pages: bool, max_pages: int, count: int) -> dict[str, Any]:
    cmd = ["birdclaw", "sync", "bookmarks", "--mode", "bird" if mode == "bird" else "auto"]
    if all_pages:
        cmd += ["--all", "--max-pages", str(max_pages)]
    else:
        cmd += ["--limit", str(count)]
    rc, out, err = _run(cmd)
    return {"command": cmd, "exit_code": rc, "stdout": out, "stderr": err, "ok": rc == 0}


def _bird_export(all_pages: bool, max_pages: int, count: int) -> dict[str, Any]:
    cmd = ["bird", "bookmarks", "--json"]
    if all_pages:
        cmd += ["--all", "--max-pages", str(max_pages)]
    else:
        cmd += ["--count", str(count)]
    rc, out, err = _run(cmd)
    if rc != 0:
        return {"command": cmd, "exit_code": rc, "stdout": out, "stderr": err, "ok": False}
    try:
        payload = json.loads(out)
    except json.JSONDecodeError as exc:
        return {
            "command": cmd,
            "exit_code": rc,
            "stdout": out[:4000],
            "stderr": err,
            "ok": False,
            "parse_error": str(exc),
        }
    bookmarks = _normalize_bookmarks(payload)
    exports = _write_json_exports(payload, bookmarks)
    db_path = _build_sqlite_index(bookmarks)
    return {
        "command": cmd,
        "exit_code": rc,
        "ok": True,
        "bookmark_count": len(bookmarks),
        "exports": exports,
        "sqlite_index": db_path,
    }


def handle_status(args: dict, **kwargs) -> str:
    bird = _which("bird")
    birdclaw = _which("birdclaw")
    bird_version = None
    birdclaw_version = None
    if bird:
        rc, out, _ = _run(["bird", "--version"])
        bird_version = out.strip() if rc == 0 else None
    if birdclaw:
        rc, out, _ = _run(["birdclaw", "--version"])
        birdclaw_version = out.strip() if rc == 0 else None
    auth_ok = False
    auth_details = ""
    if bird:
        rc, out, err = _run(["bird", "check"])
        auth_ok = rc == 0
        auth_details = _sanitize_auth_output((out or err).strip())[:1000]
    return _json(
        {
            "ok": True,
            "bird": {"path": bird, "version": bird_version},
            "birdclaw": {"path": birdclaw, "version": birdclaw_version},
            "bird_auth": {"ok": auth_ok, "details": auth_details},
            "export_dir": _path_status(EXPORT_DIR),
            "latest_json": _path_status(LATEST_JSON),
            "latest_jsonl": _path_status(LATEST_JSONL),
            "latest_sqlite": _path_status(LATEST_DB),
        }
    )


def handle_sync(args: dict, **kwargs) -> str:
    mode = (args or {}).get("mode", "auto")
    all_pages = bool((args or {}).get("all_pages", True))
    max_pages = int((args or {}).get("max_pages", 20) or 20)
    count = int((args or {}).get("count", 100) or 100)
    if mode not in {"auto", "birdclaw", "bird"}:
        return _json({"ok": False, "error": f"Unsupported mode: {mode}"})
    if not _which("bird"):
        return _json({"ok": False, "error": "bird is not installed or not on PATH"})

    attempts = []
    if mode in {"auto", "birdclaw"} and _which("birdclaw"):
        result = _birdclaw_sync(mode, all_pages, max_pages, count)
        attempts.append({"step": "birdclaw_sync", **result})
        if mode == "birdclaw" and not result["ok"]:
            return _json({"ok": False, "attempts": attempts, "error": "birdclaw sync failed"})
    elif mode == "birdclaw":
        return _json({"ok": False, "error": "birdclaw is not installed or not on PATH"})

    export_result = _bird_export(all_pages, max_pages, count)
    attempts.append({"step": "bird_export", **export_result})
    if not export_result["ok"]:
        return _json({"ok": False, "attempts": attempts, "error": "bird export failed"})
    return _json(
        {
            "ok": True,
            "attempts": attempts,
            "bookmark_count": export_result["bookmark_count"],
            "exports": export_result["exports"],
            "sqlite_index": export_result["sqlite_index"],
        }
    )


def handle_search(args: dict, **kwargs) -> str:
    query = str((args or {}).get("query", "")).strip()
    limit = int((args or {}).get("limit", 10) or 10)
    if not query:
        return _json({"ok": False, "error": "query is required"})
    if not LATEST_DB.exists():
        return _json({"ok": False, "error": f"No local index found at {LATEST_DB}. Run hermes_birdclaw_sync first."})
    conn = sqlite3.connect(LATEST_DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    rows = []
    try:
        cur.execute("SELECT tweet_id, handle, display_name, created_at, url, text FROM bookmarks_fts WHERE bookmarks_fts MATCH ? LIMIT ?", (query, limit))
        rows = cur.fetchall()
    except sqlite3.OperationalError:
        like = f"%{query}%"
        cur.execute(
            """
            SELECT tweet_id, handle, display_name, created_at, url, text
            FROM bookmarks
            WHERE text LIKE ? OR handle LIKE ? OR display_name LIKE ? OR url LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (like, like, like, like, limit),
        )
        rows = cur.fetchall()
    finally:
        conn.close()
    return _json({"ok": True, "query": query, "count": len(rows), "results": [dict(r) for r in rows]})


def handle_export(args: dict, **kwargs) -> str:
    fmt = str((args or {}).get("format", "jsonl")).lower()
    output_path = (args or {}).get("output_path")
    if fmt not in {"json", "jsonl", "csv"}:
        return _json({"ok": False, "error": f"Unsupported format: {fmt}"})
    if not LATEST_JSONL.exists():
        return _json({"ok": False, "error": "No latest bookmark export exists. Run hermes_birdclaw_sync first."})
    rows = [json.loads(line) for line in LATEST_JSONL.read_text(encoding="utf-8").splitlines() if line.strip()]
    if output_path:
        dest = Path(output_path).expanduser()
    else:
        dest = EXPORT_DIR / f"{DEFAULT_EXPORT_BASENAME}.{fmt}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "json":
        dest.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    elif fmt == "jsonl":
        with dest.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    else:
        with dest.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=["tweet_id", "handle", "display_name", "created_at", "url", "text"])
            writer.writeheader()
            for row in rows:
                writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
    return _json({"ok": True, "format": fmt, "output_path": str(dest), "count": len(rows)})
