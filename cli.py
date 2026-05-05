#!/usr/bin/env python3
"""CLI client for the Agentic Triage System."""

import argparse
import json
import sys

import httpx

DEFAULT_BACKEND = "http://localhost:8000"


def submit_and_stream(message: str, backend_url: str) -> None:
    print(f"\n>>> Submitting: {message!r}\n")

    try:
        r = httpx.post(f"{backend_url}/triage/submit", json={"message": message}, timeout=10.0)
        r.raise_for_status()
    except httpx.HTTPError as e:
        print(f"[ERROR] Submit failed: {e}")
        sys.exit(1)

    job_id = r.json()["job_id"]
    print(f"Job ID: {job_id}\n{'-' * 50}")

    with httpx.Client(timeout=None) as client:
        with client.stream("GET", f"{backend_url}/triage/stream/{job_id}") as response:
            for line in response.iter_lines():
                if not line or line.startswith(":"):
                    continue
                if not line.startswith("data: "):
                    continue
                raw = line[len("data: "):]
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                node = event.get("node", "")
                status = event.get("status", "")
                payload = event.get("payload") or {}

                icon = {"started": "⏳", "done": "✅", "retry": "🔄", "waiting": "🕐", "error": "❌"}.get(status, "❓")
                print(f"{icon}  [{node}] {status.upper()}")

                if payload:
                    for k, v in payload.items():
                        if v is not None:
                            print(f"     {k}: {v}")

                if node == "HITL" and status == "waiting":
                    print("\n⚠️  Human approval required.")
                    choice = input("   Approve? [y/n]: ").strip().lower()
                    decision_url = f"{backend_url}/hitl/{job_id}/{'approve' if choice == 'y' else 'reject'}"
                    comment = input("   Comment (optional): ").strip() or None
                    try:
                        httpx.post(decision_url, json={"comment": comment}, timeout=5.0).raise_for_status()
                        print(f"   → {'Approved' if choice == 'y' else 'Rejected'}\n")
                    except httpx.HTTPError as e:
                        print(f"   [ERROR] HITL action failed: {e}")

                if node == "Orchestrator" and status in ("done", "error"):
                    print(f"\n{'=' * 50}")
                    if status == "error":
                        print(f"❌ Workflow failed: {payload.get('reason', 'unknown')}")
                    else:
                        if payload.get("final_response"):
                            print(f"✅ Final response:\n\n{payload['final_response']}")
                        if payload.get("github_issue_url"):
                            print(f"\n📎 GitHub issue: {payload['github_issue_url']}")
                    print("=" * 50)
                    return


def main() -> None:
    parser = argparse.ArgumentParser(description="Agentic Triage System CLI")
    parser.add_argument("message", nargs="?", help="Message to submit (omit for interactive mode)")
    parser.add_argument("--url", default=DEFAULT_BACKEND, help=f"Backend URL (default: {DEFAULT_BACKEND})")
    args = parser.parse_args()

    if args.message:
        submit_and_stream(args.message, args.url)
    else:
        print("Agentic Triage System — interactive mode (Ctrl+C to quit)\n")
        while True:
            try:
                message = input("Enter message: ").strip()
                if message:
                    submit_and_stream(message, args.url)
                    print()
            except (KeyboardInterrupt, EOFError):
                print("\nBye.")
                break


if __name__ == "__main__":
    main()
