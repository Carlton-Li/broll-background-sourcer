#!/usr/bin/env python3
"""End-to-end pipeline for script -> queries -> Pexels B-roll leads."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parent
QUERY_SCRIPT = ROOT / "generate_broll_queries.py"
PEXELS_SCRIPT = ROOT / "search_pexels_videos.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate ranked B-roll search leads from script text.")
    parser.add_argument("--text", help="Inline script text.")
    parser.add_argument("--text-file", help="Path to source text.")
    parser.add_argument("--style", default="documentary", help="Query style bias.")
    parser.add_argument("--max-queries", type=int, default=10, help="Maximum number of search queries.")
    parser.add_argument("--results-per-query", type=int, default=6, help="Pexels results per query.")
    parser.add_argument("--min-duration", type=int, default=5, help="Minimum clip duration.")
    parser.add_argument("--max-duration", type=int, default=25, help="Maximum clip duration.")
    parser.add_argument("--orientation", default="landscape", choices=["landscape", "portrait", "square"])
    parser.add_argument("--output-dir", default="broll-output", help="Directory for generated files.")
    parser.add_argument("--download-top", type=int, default=0, help="Download the top N clips.")
    return parser.parse_args()


def load_text(args: argparse.Namespace) -> str:
    if args.text:
        return args.text.strip()
    if args.text_file:
        return pathlib.Path(args.text_file).read_text(encoding="utf-8").strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    raise SystemExit("Provide --text, --text-file, or stdin.")


def run_json(command: list[str], stdin_text: str | None = None) -> dict:
    proc = subprocess.run(
        command,
        input=stdin_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def rank_item(item: dict, query_index: int) -> int:
    file_info = item.get("best_file") or {}
    width = file_info.get("width", 0) or 0
    duration = item.get("duration", 0) or 0
    score = 100 - (query_index * 3)
    if 6 <= duration <= 18:
        score += 15
    elif duration > 0:
        score += max(0, 10 - abs(duration - 12))
    if width >= 1920:
        score += 15
    elif width >= 1280:
        score += 8
    if item.get("image"):
        score += 2
    return score


def build_manifest(query_payload: dict, search_results: list[dict]) -> list[dict]:
    seen_ids: set[int] = set()
    manifest: list[dict] = []
    query_lookup = {entry["query"]: entry for entry in query_payload["queries"]}

    for query_index, result in enumerate(search_results):
        query = result["query"]
        reason = query_lookup.get(query, {}).get("reason", "")
        for video in result["results"]:
            video_id = video.get("id")
            if video_id in seen_ids:
                continue
            seen_ids.add(video_id)
            manifest.append(
                {
                    "score": rank_item(video, query_index),
                    "query": query,
                    "reason": reason,
                    "video": video,
                }
            )

    manifest.sort(key=lambda item: item["score"], reverse=True)
    return manifest


def write_report(output_dir: pathlib.Path, text: str, query_payload: dict, manifest: list[dict]) -> None:
    lines = [
        "# B-Roll Search Report",
        "",
        "## Source Text",
        "",
        text,
        "",
        "## Query Plan",
        "",
    ]
    for entry in query_payload["queries"]:
        lines.append(f"- `{entry['query']}`")
        lines.append(f"  reason: {entry['reason']}")
    lines.append("")
    lines.append("## Ranked Results")
    lines.append("")
    for idx, item in enumerate(manifest, start=1):
        video = item["video"]
        best_file = video.get("best_file") or {}
        creator = (video.get("user") or {}).get("name", "unknown")
        lines.append(f"{idx}. score={item['score']} query=`{item['query']}` creator=`{creator}`")
        lines.append(f"   duration={video.get('duration')}s resolution={best_file.get('width')}x{best_file.get('height')}")
        lines.append(f"   page={video.get('url')}")
        if best_file.get("link"):
            lines.append(f"   file={best_file.get('link')}")
    (output_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def download_clip(output_dir: pathlib.Path, item: dict, rank: int) -> None:
    video = item["video"]
    best_file = video.get("best_file") or {}
    link = best_file.get("link")
    if not link:
        return
    suffix = ".mp4"
    clip_name = f"{rank:02d}-pexels-{video['id']}{suffix}"
    clip_path = output_dir / clip_name
    subprocess.run(
        [
            "curl.exe",
            "-k",
            "--silent",
            "--show-error",
            "--fail",
            "--location",
            link,
            "--output",
            str(clip_path),
        ],
        check=True,
    )
    meta = {
        "source": "pexels",
        "query": item["query"],
        "reason": item["reason"],
        "score": item["score"],
        "video": video,
    }
    (output_dir / f"{clip_name}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    text = load_text(args)
    output_dir = pathlib.Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    query_payload = run_json(
        [
            sys.executable,
            str(QUERY_SCRIPT),
            "--style",
            args.style,
            "--max-queries",
            str(args.max_queries),
            "--json",
        ],
        stdin_text=text,
    )

    search_results = []
    pexels_available = bool(os.environ.get("PEXELS_API_KEY"))
    if pexels_available:
        for entry in query_payload["queries"]:
            result = run_json(
                [
                    sys.executable,
                    str(PEXELS_SCRIPT),
                    "--query",
                    entry["query"],
                    "--per-page",
                    str(args.results_per_query),
                    "--min-duration",
                    str(args.min_duration),
                    "--max-duration",
                    str(args.max_duration),
                    "--orientation",
                    args.orientation,
                ]
            )
            search_results.append(result)

    manifest = build_manifest(query_payload, search_results) if search_results else []

    (output_dir / "query-plan.json").write_text(json.dumps(query_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "search-results.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(output_dir, text, query_payload, manifest)

    if args.download_top > 0 and manifest:
        downloads_dir = output_dir / "downloads"
        downloads_dir.mkdir(exist_ok=True)
        for rank, item in enumerate(manifest[: args.download_top], start=1):
            download_clip(downloads_dir, item, rank)

    summary = {
        "output_dir": str(output_dir),
        "queries": len(query_payload["queries"]),
        "results": len(manifest),
        "pexels_search_performed": pexels_available,
    }
    json.dump(summary, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
