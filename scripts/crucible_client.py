#!/usr/bin/env python3
"""Small stdlib client for the local Crucible HTTP API."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Iterable


DEFAULT_BASE_URL = "http://127.0.0.1:3001"


class CrucibleError(RuntimeError):
    """Raised when Crucible cannot fulfill a local API request."""


@dataclass(frozen=True)
class ClientConfig:
    base_url: str
    timeout: float


def normalize_base_url(base_url: str) -> str:
    return base_url.rstrip("/")


def build_url(config: ClientConfig, path: str) -> str:
    return f"{normalize_base_url(config.base_url)}{path}"


def decode_error_body(error: urllib.error.HTTPError) -> str:
    try:
        body = error.read().decode("utf-8", errors="replace")
    except Exception:
        body = ""
    if not body:
        return error.reason
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        return body
    if isinstance(parsed, dict) and isinstance(parsed.get("error"), str):
        return parsed["error"]
    return body


def request_json(
    config: ClientConfig,
    method: str,
    path: str,
    payload: dict[str, object] | None = None,
) -> dict[str, object]:
    data = None
    headers: dict[str, str] = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(
        build_url(config, path),
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=config.timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        raise CrucibleError(f"HTTP {error.code}: {decode_error_body(error)}") from error
    except urllib.error.URLError as error:
        raise CrucibleError(str(error.reason)) from error

    if not raw:
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise CrucibleError(f"Expected JSON object, got {type(parsed).__name__}")
    return parsed


def create_session(config: ClientConfig) -> str:
    response = request_json(config, "POST", "/api/sessions")
    session_id = response.get("sessionId")
    if not isinstance(session_id, str) or not session_id:
        raise CrucibleError("Missing sessionId in /api/sessions response")
    return session_id


def iter_sse_events(
    config: ClientConfig,
    session_id: str,
    text: str,
) -> Iterable[dict[str, object]]:
    payload = json.dumps({"text": text}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        build_url(config, f"/api/sessions/{session_id}/messages"),
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=config.timeout) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data: "):
                    continue
                raw_event = line.removeprefix("data: ").strip()
                if not raw_event:
                    continue
                event = json.loads(raw_event)
                if isinstance(event, dict):
                    yield event
    except urllib.error.HTTPError as error:
        raise CrucibleError(f"HTTP {error.code}: {decode_error_body(error)}") from error
    except urllib.error.URLError as error:
        raise CrucibleError(str(error.reason)) from error


def summarize_send(
    config: ClientConfig,
    text: str,
    session_id: str | None,
    include_events: bool,
) -> dict[str, object]:
    actual_session_id = session_id or create_session(config)
    assistant_chunks: list[str] = []
    strategy_cards: list[dict[str, object]] = []
    retorts: list[dict[str, object]] = []
    errors: list[str] = []
    events: list[dict[str, object]] = []

    for event in iter_sse_events(config, actual_session_id, text):
        if include_events:
            events.append(event)

        event_type = event.get("type")
        if event_type == "text_delta" and isinstance(event.get("text"), str):
            assistant_chunks.append(event["text"])
        elif event_type == "strategy_card_update":
            strategy_cards.append(event)
        elif event_type == "retort_insight":
            retorts.append(event)
        elif event_type == "error" and isinstance(event.get("message"), str):
            errors.append(event["message"])

    result: dict[str, object] = {
        "connected": True,
        "sessionId": actual_session_id,
        "assistantText": "".join(assistant_chunks),
        "strategyCardUpdates": strategy_cards,
        "retorts": retorts,
        "errors": errors,
    }
    if include_events:
        result["events"] = events
    return result


def print_json(value: dict[str, object]) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def command_check(config: ClientConfig) -> int:
    try:
        request_json(config, "GET", "/api/topology")
    except CrucibleError as error:
        print_json({
            "connected": False,
            "baseUrl": normalize_base_url(config.base_url),
            "error": str(error),
        })
        return 2

    print_json({
        "connected": True,
        "baseUrl": normalize_base_url(config.base_url),
        "probe": "/api/topology",
    })
    return 0


def command_session(config: ClientConfig) -> int:
    print_json({"sessionId": create_session(config)})
    return 0


def command_send(config: ClientConfig, args: argparse.Namespace) -> int:
    result = summarize_send(
        config,
        text=args.text,
        session_id=args.session_id,
        include_events=args.include_events,
    )
    print_json(result)
    return 0


def command_statement(
    config: ClientConfig,
    path: str,
    statement: str,
) -> int:
    print_json(request_json(config, "POST", path, {"statement": statement}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Client for local Crucible")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--timeout", type=float, default=120.0)

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check")
    subparsers.add_parser("session")

    send_parser = subparsers.add_parser("send")
    send_parser.add_argument("--text", required=True)
    send_parser.add_argument("--session-id")
    send_parser.add_argument("--include-events", action="store_true")

    declare_parser = subparsers.add_parser("declare-principle")
    declare_parser.add_argument("--statement", required=True)

    pass_parser = subparsers.add_parser("quick-pass")
    pass_parser.add_argument("--statement", required=True)

    quick_parser = subparsers.add_parser("quick-record")
    quick_parser.add_argument("--statement", required=True)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    config = ClientConfig(base_url=args.base_url, timeout=args.timeout)

    try:
        if args.command == "check":
            return command_check(config)
        if args.command == "session":
            return command_session(config)
        if args.command == "send":
            return command_send(config, args)
        if args.command == "declare-principle":
            return command_statement(config, "/api/principles/declare", args.statement)
        if args.command == "quick-pass":
            return command_statement(config, "/api/quick-pass", args.statement)
        if args.command == "quick-record":
            return command_statement(config, "/api/quick-record", args.statement)
    except CrucibleError as error:
        print_json({
            "connected": False,
            "baseUrl": normalize_base_url(config.base_url),
            "error": str(error),
        })
        return 1

    parser.error(f"Unknown command: {args.command}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
