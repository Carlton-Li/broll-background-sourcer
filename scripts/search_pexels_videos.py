#!/usr/bin/env python3
"""Search Pexels videos and emit normalized JSON results."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse


API_ROOT = "https://api.pexels.com/videos/search"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search Pexels videos for one query.")
    parser.add_argument("--query", required=True, help="Search query.")
    parser.add_argument("--per-page", type=int, default=8, help="Number of videos to request.")
    parser.add_argument("--page", type=int, default=1, help="Page number.")
    parser.add_argument("--min-duration", type=int, default=5, help="Minimum duration in seconds.")
    parser.add_argument("--max-duration", type=int, default=25, help="Maximum duration in seconds.")
    parser.add_argument(
        "--orientation",
        default="landscape",
        choices=["landscape", "portrait", "square"],
        help="Preferred orientation.",
    )
    return parser.parse_args()


def require_api_key() -> str:
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        raise SystemExit("PEXELS_API_KEY is required.")
    return api_key


def choose_best_file(video_files: list[dict]) -> dict | None:
    sorted_files = sorted(
        video_files,
        key=lambda item: (
            item.get("width", 0) >= 1920,
            item.get("width", 0),
            item.get("height", 0),
        ),
        reverse=True,
    )
    return sorted_files[0] if sorted_files else None


def search(query: str, api_key: str, per_page: int, page: int, min_duration: int, max_duration: int, orientation: str) -> dict:
    params = {
        "query": query,
        "per_page": per_page,
        "page": page,
        "min_duration": min_duration,
        "max_duration": max_duration,
        "orientation": orientation,
    }
    url = f"{API_ROOT}?{urllib.parse.urlencode(params)}"
    proc = subprocess.run(
        [
            "curl.exe",
            "--silent",
            "--show-error",
            "--fail",
            "-H",
            f"Authorization: {api_key}",
            "-H",
            "Accept: application/json",
            url,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    data = json.loads(proc.stdout)

    normalized = []
    for video in data.get("videos", []):
        best_file = choose_best_file(video.get("video_files", []))
        normalized.append(
            {
                "id": video.get("id"),
                "width": video.get("width"),
                "height": video.get("height"),
                "duration": video.get("duration"),
                "url": video.get("url"),
                "image": video.get("image"),
                "user": video.get("user", {}),
                "best_file": best_file,
                "video_files": video.get("video_files", []),
                "video_pictures": video.get("video_pictures", []),
            }
        )

    return {"query": query, "page": page, "per_page": per_page, "results": normalized}


def main() -> None:
    args = parse_args()
    api_key = require_api_key()
    result = search(
        query=args.query,
        api_key=api_key,
        per_page=args.per_page,
        page=args.page,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
        orientation=args.orientation,
    )
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
