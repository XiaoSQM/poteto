"""Local Poteto checks for the current Codex turn. No writes or network calls."""
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
from urllib.parse import urldefrag
from uuid import UUID


def current_log(digests):
    uid = str(UUID(os.environ["CODEX_THREAD_ID"]))
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    # Resuming a chat can add a _UUID suffix and cross dates.
    logs = (home / "sessions").glob(f"????/??/??/rollout-*-{uid}*.jsonl")
    log = max((p for p in logs if p.stem.endswith(uid) or f"-{uid}_" in p.stem),
              key=lambda p: p.stat().st_mtime_ns)
    with log.open("rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as stream:
        meta = json.loads(stream.readline())
        if meta["type"] != "session_meta" or meta["payload"]["id"] != uid:
            raise ValueError()
        # Seek directly to this turn. No conversation history is needed for a
        # normal check. Only reuse Word receipts for explicitly supplied hashes.
        pos = max(stream.rfind(b'"type":"task_started"'), stream.rfind(b'"type": "task_started"'))
        if pos < 0:
            raise ValueError()
        start = stream.rfind(b"\n", 0, pos) + 1
        if digests:
            keys = [d.encode() for d in digests]
            while stream.tell() < start:
                row = stream.readline()
                if ((b'"custom_tool_call"' in row[:300] and b"read_requirements.py" in row)
                        or (b'"custom_tool_call_output"' in row[:300] and b"POTETO_DOC status=" in row
                            and any(key in row for key in keys))):
                    entry = json.loads(row)
                    if entry["type"] == "response_item":
                        yield "word_receipt", entry["payload"]
        stream.seek(start)
        for row in iter(stream.readline, b""):
            if not row.endswith(b"\n"):
                break
            if any(tag in row[:480] for tag in (
                    b'"task_started"', b'"task_complete"', b'"turn_aborted"', b'"custom_tool_call"',
                    b'"custom_tool_call_output"', b'"function_call"', b'"SubAgentActivity"',
                    b'"agent_message"', b'"final_answer"')):
                entry = json.loads(row)
                yield entry["type"], entry["payload"]


def plain(value):
    if isinstance(value, list):
        return "\n".join(b.get("text", "") for b in value if isinstance(b, dict))
    return value if isinstance(value, str) else ""


def body(value, word=False):
    text = plain(value).split("Output:\n", 1)[-1].strip()
    if text.startswith(("{", "[")):
        try:
            result = json.loads(text)
        except ValueError:
            return text
        if isinstance(result, dict):
            # The reader returns the maximum per-file status, with receipts even
            # for partial reads (1) and unreadable files (2).
            codes = (0, 1, 2, None) if word else (0, None)
            return result.get("output", "") if result.get("exit_code") in codes else ""
        if isinstance(result, list) and all(isinstance(s, str) for s in result):
            return "\n".join(result)
    return text


def normalize(text):
    return "".join(text.casefold().split())


def page(url):
    return urldefrag(url)[0].rstrip("/")


def has_passage(text, link, quote):
    # Do not let the title, search snippets, or lines on another page match.
    blocks = re.split(r"(?m)^.*?\((https?://[^\n]+?)\)\s*\n[^\n]*?\bturn\d+(?:view|search)\d+\b", text)
    for url, block in zip(blocks[1::2], blocks[2::2]):
        aliases = {page(u) for u in url.split(" ; rewritten summary of ")}
        if page(link) not in aliases or not re.search(r"Source:\s*(open|find)\(", block.split("\n")[0]):
            continue
        expected, previous, tail = normalize(quote), None, ""
        for n, pdf, line in re.findall(r"(?m)^L(\d+)(@P\d+)?:[ \t]*(.*)$", block):
            if previous != (int(n) - 1, pdf):
                tail = ""
            segment = tail + normalize(line)
            if expected in segment:
                return True
            tail, previous = segment[-len(expected):], (int(n), pdf)
    return False


def word_files(paths, errors):
    files = {}
    for i, path in enumerate(paths, 1):
        if path.suffix.lower() not in (".doc", ".docx") or str(path).replace("\\", "/").startswith("//"):
            errors.append(f"word_{i}_invalid")
            continue
        try:
            with path.open("rb") as stream:
                files[hashlib.file_digest(stream, "sha256").hexdigest()] = i
        except OSError:
            errors.append(f"word_{i}_unavailable")
    return files


def inspect(args):
    errors = []
    files = word_files(args.word, errors)
    confirmed, requests, docs = {}, {}, set()
    active = False
    for kind, p in current_log(files):
        event = p.get("type")
        if kind == "event_msg" and event == "task_started":
            active, web, search, original, unknown_file = True, False, False, False, False
            requests, spawns, reviewers, docs = {}, {}, {}, set()
        elif not active and kind != "word_receipt":
            continue
        elif kind == "event_msg" and event in ("task_complete", "turn_aborted"):
            active = False
        elif kind == "event_msg" and event == "item_completed":
            item = p.get("item", {})
            path = item.get("agent_path", "")
            if (item.get("type") == "SubAgentActivity" and item.get("kind") == "started"
                    and spawns.get(item.get("id")) == path.split("/")[-1]):
                reviewers[path] = "WAIT"
        elif kind not in ("response_item", "word_receipt"):
            continue
        elif event == "message" and p.get("role") == "assistant" and p.get("phase") in ("final_answer", "final"):
            active = False
        elif event == "function_call" and p.get("name") == "spawn_agent":
            spec = json.loads(p["arguments"])
            name = spec.get("task_name", "")
            if spec.get("fork_turns") == "none" and re.fullmatch(r"poteto_review_?\d*", name):
                spawns[p["call_id"]] = name
        elif event == "function_call" and p.get("name") == "followup_task":
            target = json.loads(p["arguments"]).get("target")
            for author in reviewers:
                if target in (author, author.rsplit("/", 1)[-1]):
                    reviewers[author] = "WAIT"
        elif event == "agent_message" and p.get("author") in reviewers:
            msg = plain(p["content"])
            author = p["author"]
            if p.get("recipient") == author.rsplit("/", 1)[0] and msg.startswith("Message Type: FINAL_ANSWER"):
                result = re.search(r"\nPayload:\s*POTETO_REVIEW (PASS|FIX|ASK)\s*\|\s*\S", msg)
                reviewers[author] = result[1] if result else "UNKNOWN"
        elif event == "custom_tool_call" and p.get("name") == "exec":
            code = p["input"]
            if active and re.search(r"\btools\.web__run\s*\(", code):
                web = True
                requests[p["call_id"]] = set(re.findall(r"""\b(search_query|open|find)['"]?\s*:\s*\[""", code))
            elif re.search(r"\btools\.exec_command\s*\(", code) and "read_requirements.py" in code:
                requests[p["call_id"]] = {"word"}
        elif event == "custom_tool_call_output" and p.get("call_id") in requests:
            actions = requests.pop(p["call_id"])
            text = body(p["output"], "word" in actions)
            if "word" in actions:
                receipts = re.findall(r"(?m)^POTETO_DOC status=(\w+) sha256=([a-f0-9]{64}|-) comments=\d+\s*$", text)
                if receipts:
                    unknown_file = any(digest == "-" for _, digest in receipts)
                for status, digest in receipts:
                    if digest == "-":
                        continue
                    docs.add(digest)
                    confirmed[digest] = status
            if "search_query" in actions and re.search(r"\bturn\d+search\d+\W{0,5}\[wordlim:", text):
                search = True
            if actions & {"open", "find"} and args.source and args.anchor:
                original |= has_passage(text, args.source, args.anchor)

    if not active:
        return ["no_active_turn"]
    if args.offline:
        if web:
            errors.append("offline_web_call")
    else:
        if not search:
            errors.append("search_result_missing")
        if not args.anchor or len(re.findall(r"\w", args.anchor)) < 4 or not original:
            errors.append("page_or_passage_missing")
    for digest, i in files.items():
        if confirmed.get(digest) != "OK":
            errors.append(f"word_{i}_unread_partial_or_changed")
    if docs - files.keys():
        errors.append("word_argument_missing")
    if unknown_file:
        errors.append("word_read_failed")
    need_review = not args.simple or len(files) > 1 or reviewers or spawns
    if need_review and (len(reviewers) < len(spawns) or set(reviewers.values()) != {"PASS"}):
        errors.append("review_missing_or_unresolved")
    return errors


def main():
    parser = argparse.ArgumentParser(description="核对本线程本轮的来源、Word 材料及独立评审记录")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--source", help="已打开的公开原文 URL")
    group.add_argument("--offline", choices=("user", "privacy"))
    parser.add_argument("--anchor", help="同一原文中的短语，至少四个文字或数字")
    parser.add_argument("--word", action="append", type=Path, default=[])
    parser.add_argument("--simple", action="store_true", help="简单任务无需独立评审")
    args = parser.parse_args()
    try:
        errors = inspect(args)
    except (OSError, KeyError, TypeError, ValueError, StopIteration, AttributeError):
        errors = ["trace_unavailable"]
    if errors:
        print("POTETO_CHECK STOP", *errors)
        return 1
    review = "optional" if args.simple and len(args.word) < 2 else "confirmed"
    print(f"POTETO_CHECK PASS source={args.offline or 'passage'} word={len(args.word)} review={review}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
