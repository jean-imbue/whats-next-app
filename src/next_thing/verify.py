"""The Slack double-check: before a Slack-sourced to-do is shown, read the whole thread it came from
(everything said after, by anyone) and the user's own recent messages anywhere, and take off whatever
is already done, answered, decided, or handed off.

The first pass only sees search matches, so a later answer in a thread, or the user saying "done" in a
status update elsewhere, slips past it. This pass reads the threads themselves.
"""

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from next_thing.claude_p import claude_p_completion
from next_thing.fetch import SLACK_WORKSPACE_URL, SOURCE_ERRORS, _json
from next_thing.plan import PLAN_MODEL, _extract_json

MAX_TASKS = 30
MAX_THREAD_MESSAGES = 40

VERIFY_SYSTEM = """You double-check one person's to-do list against Slack before they see it. \
You are strict: a to-do that is already handled wastes their time. Reply with JSON only."""

VERIFY_INSTRUCTIONS = """{name}'s to-do list has these Slack-sourced items. For each one you get every \
message in the Slack threads it came from (oldest first, {name}'s own messages marked ME), and below \
that {name}'s own recent Slack messages anywhere.

Mark an item settled when the messages show any of these:
- {name} already did it, or said it is done (a check mark, "done", "sent", "shipped", "posted"), \
in the thread or in a status update anywhere.
- {name} already replied with what was asked (an answer, a decision, the thing requested).
- Someone else answered or decided it, so nothing is left for {name} to do.
- It was handed to someone else, or dropped, or is no longer needed.
- The item is only a question {name} asked others, and it has been answered.
Keep it when {name} only said they will do it later ("will do", "on it", "tomorrow") and nothing \
shows it done since, or when you are unsure.

ITEMS:
{items}

{name}'S RECENT MESSAGES:
{mine}

Return {{"settled": [{{"id": "item id", "why": "under 25 words, what shows it is handled", \
"url": "link of the message that shows it"}}]}}. List only settled items."""


def _thread_of(url: str) -> tuple[str, str] | None:
    """(channel, thread ts) from a Slack permalink."""
    m = re.search(r"/archives/([A-Z0-9]+)/p(\d{10})(\d{6})", url or "")
    if not m:
        return None
    ts = (parse_qs(urlparse(url).query).get("thread_ts") or [f"{m.group(2)}.{m.group(3)}"])[0]
    return m.group(1), ts


def _permalink(channel: str, ts: str, thread: str) -> str:
    return f"{SLACK_WORKSPACE_URL}/archives/{channel}/p{ts.replace('.', '')}?thread_ts={thread}"


def _thread_lines(channel: str, thread: str, my_id: str | None, raw: dict[str, Any]) -> list[str]:
    data = _json(["-G", "https://slack.com/api/conversations.replies",
                  "--data-urlencode", f"channel={channel}", "--data-urlencode", f"ts={thread}",
                  "--data-urlencode", "limit=200"])
    raw[f"{channel}:{thread}"] = data
    lines = []
    for m in (data.get("messages") or [])[-MAX_THREAD_MESSAGES:]:
        who = "ME" if my_id and m.get("user") == my_id else (m.get("user") or "someone")
        text = re.sub(r"\s+", " ", m.get("text") or "")[:600]
        lines.append(f"  [{who}] {text}  <{_permalink(channel, m.get('ts', ''), thread)}>")
    return lines


def verify_slack_tasks(
    tasks: list[dict[str, Any]], *, name: str, raw_dir: Path,
) -> tuple[list[dict[str, str]], float]:
    """Return (settled [{id, reply_text, reply_url}], cost). ``tasks`` carry id, title and links."""
    slack_json = raw_dir / "slack.json"
    slack = json.loads(slack_json.read_text()) if slack_json.exists() else {}
    my_id = slack.get("my_user_id")
    checked = [t for t in tasks if any(_thread_of(link.get("url", "")) for link in t.get("links") or [])][:MAX_TASKS]
    if not checked:
        return [], 0.0
    raw: dict[str, Any] = {}
    blocks = []
    for t in checked:
        lines = [f"ID {t['id']}: {t['title']}"]
        threads = {th for link in t.get("links") or [] if (th := _thread_of(link.get("url", "")))}
        for channel, thread in sorted(threads)[:3]:
            lines.append(f" Thread {channel}:")
            try:
                lines += _thread_lines(channel, thread, my_id, raw)
            except SOURCE_ERRORS:
                lines.append("  (could not read this thread)")
        blocks.append("\n".join(lines))
    (raw_dir / "verify_threads.json").write_text(json.dumps(raw))
    mine = sorted(
        (m for key, resp in (slack.get("responses") or {}).items() if key.startswith("from_me")
         for m in resp.get("messages", {}).get("matches", [])),
        key=lambda m: float(m.get("ts") or 0),
    )[-80:]
    mine_text = "\n".join(
        f"- {re.sub(r'\s+', ' ', m.get('text') or '')[:500]}  <{m.get('permalink', '')}>" for m in mine
    ) or "none"
    prompt = VERIFY_INSTRUCTIONS.format(name=name, items="\n\n".join(blocks), mine=mine_text)
    result = claude_p_completion(prompt, system=VERIFY_SYSTEM, model=PLAN_MODEL)
    data = _extract_json(result.text)
    ids = {t["id"] for t in checked}
    settled = [
        {"id": str(s["id"]), "reply_text": str(s.get("why") or "")[:300], "reply_url": str(s.get("url") or "")}
        for s in data.get("settled", []) if isinstance(s, dict) and str(s.get("id")) in ids
    ]
    (raw_dir / "verify.json").write_text(json.dumps({"settled": settled, "cost_usd": result.cost_usd}, indent=1))
    return settled, result.cost_usd or 0.0
