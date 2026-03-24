#!/usr/bin/env python3
"""Turn a narration script into practical B-roll search queries.

The script is intentionally heuristic-first so it works without any extra AI API.
It supports Chinese and English input by mapping concepts to reusable search packs.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import OrderedDict


THEME_PACKS = {
    "office": {
        "patterns": ["办公室", "上班", "白领", "打工", "公司", "职场", "office", "work", "corporate"],
        "queries": [
            "office typing computer",
            "open office workers",
            "employee walking hallway",
            "meeting room corporate",
        ],
    },
    "city": {
        "patterns": ["城市", "都市", "通勤", "地铁", "city", "urban", "commute", "subway"],
        "queries": [
            "city crowd timelapse",
            "people walking downtown",
            "subway commuters",
            "traffic night city",
        ],
    },
    "factory": {
        "patterns": ["流水线", "工厂", "生产", "机器", "factory", "assembly", "industrial", "machine"],
        "queries": [
            "factory conveyor belt",
            "industrial machine close up",
            "warehouse workers",
            "manufacturing assembly line",
        ],
    },
    "technology": {
        "patterns": ["算法", "数据", "人工智能", "科技", "互联网", "technology", "algorithm", "data", "ai"],
        "queries": [
            "computer code screen",
            "server room lights",
            "data center cinematic",
            "technology abstract close up",
        ],
    },
    "finance": {
        "patterns": ["消费", "资本", "金钱", "市场", "经济", "finance", "money", "market", "economy"],
        "queries": [
            "stock market screen",
            "counting money hands",
            "shopping mall crowd",
            "cash register close up",
        ],
    },
    "news": {
        "patterns": ["新闻", "媒体", "舆论", "采访", "news", "media", "report", "press"],
        "queries": [
            "news studio broadcast",
            "camera crew filming",
            "microphone interview close up",
            "television static screen",
        ],
    },
    "history": {
        "patterns": ["历史", "时代", "档案", "过去", "history", "archive", "vintage", "old"],
        "queries": [
            "old books archive",
            "museum hallway",
            "vintage television static",
            "historical documents hands",
        ],
    },
    "war": {
        "patterns": ["战争", "冲突", "军事", "war", "conflict", "military"],
        "queries": [
            "soldiers silhouette",
            "military vehicle smoke",
            "barbed wire close up",
            "war memorial flags",
        ],
    },
    "education": {
        "patterns": ["教育", "学习", "学校", "书", "education", "study", "school", "book"],
        "queries": [
            "student reading book",
            "library aisle cinematic",
            "hand writing notes",
            "empty classroom",
        ],
    },
    "loneliness": {
        "patterns": ["孤独", "疏离", "空虚", "lonely", "isolation", "alone"],
        "queries": [
            "person sitting alone window",
            "empty street night",
            "silhouette walking alone",
            "rainy window close up",
        ],
    },
    "pressure": {
        "patterns": ["焦虑", "压力", "压抑", "疲惫", "anxiety", "pressure", "stress", "burnout"],
        "queries": [
            "person rubbing eyes office",
            "late night computer work",
            "crowd rush hour",
            "rain city neon",
        ],
    },
    "hope": {
        "patterns": ["希望", "治愈", "平静", "恢复", "hope", "calm", "healing", "peaceful"],
        "queries": [
            "sunrise mountain calm",
            "ocean waves peaceful",
            "sunlight through trees",
            "person looking horizon",
        ],
    },
    "surveillance": {
        "patterns": ["监控", "规训", "控制", "surveillance", "control", "discipline"],
        "queries": [
            "security camera close up",
            "monitor wall screens",
            "facial recognition interface",
            "people crossing street top view",
        ],
    },
}

STYLE_SUFFIXES = {
    "documentary": ["documentary", "realistic"],
    "cinematic": ["cinematic", "moody"],
    "news": ["news style", "editorial"],
    "minimal": ["minimal", "clean"],
    "urban": ["urban", "street"],
}

FALLBACK_QUERIES = [
    "city crowd timelapse",
    "office typing computer",
    "people walking street slow motion",
    "rainy window close up",
    "factory conveyor belt",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate B-roll search queries from text.")
    parser.add_argument("--text", help="Inline text to analyze.")
    parser.add_argument("--text-file", help="Path to a UTF-8 text file.")
    parser.add_argument(
        "--style",
        default="documentary",
        choices=sorted(STYLE_SUFFIXES.keys()),
        help="Bias the query tone toward a common B-roll style.",
    )
    parser.add_argument(
        "--max-queries",
        type=int,
        default=12,
        help="Maximum number of final search queries.",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def load_text(args: argparse.Namespace) -> str:
    if args.text:
        return args.text.strip()
    if args.text_file:
        with open(args.text_file, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    raise SystemExit("Provide --text, --text-file, or stdin.")


def normalize(text: str) -> str:
    lowered = text.lower()
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered


def choose_packs(text: str) -> list[str]:
    matches: list[str] = []
    for pack_name, pack in THEME_PACKS.items():
        if any(pattern in text for pattern in pack["patterns"]):
            matches.append(pack_name)
    return matches


def extract_ascii_keywords(text: str) -> list[str]:
    words = re.findall(r"[a-z]{4,}", text)
    stop = {"that", "this", "with", "from", "into", "have", "been", "they", "them", "their", "about"}
    ordered: list[str] = []
    for word in words:
        if word in stop or word in ordered:
            continue
        ordered.append(word)
    return ordered[:8]


def build_queries(text: str, style: str, max_queries: int) -> dict:
    packs = choose_packs(text)
    suffixes = STYLE_SUFFIXES[style]

    ranked_queries: "OrderedDict[str, dict]" = OrderedDict()
    for pack_name in packs:
        for base_query in THEME_PACKS[pack_name]["queries"]:
            for suffix in suffixes:
                query = f"{base_query} {suffix}".strip()
                ranked_queries.setdefault(
                    query,
                    {"query": query, "source_pack": pack_name, "reason": f"Matched theme pack: {pack_name}"},
                )

    ascii_keywords = extract_ascii_keywords(text)
    if ascii_keywords:
        for keyword in ascii_keywords[:4]:
            query = f"{keyword} b roll {suffixes[0]}".strip()
            ranked_queries.setdefault(
                query,
                {"query": query, "source_pack": "keyword", "reason": f"Derived from keyword: {keyword}"},
            )

    if not ranked_queries:
        for fallback in FALLBACK_QUERIES:
            query = f"{fallback} {suffixes[0]}".strip()
            ranked_queries[query] = {
                "query": query,
                "source_pack": "fallback",
                "reason": "No strong theme match; using broad reusable B-roll queries",
            }

    final_queries = list(ranked_queries.values())[:max_queries]
    return {
        "style": style,
        "matched_packs": packs,
        "keywords": ascii_keywords,
        "queries": final_queries,
    }


def main() -> None:
    args = parse_args()
    text = load_text(args)
    result = build_queries(normalize(text), args.style, args.max_queries)

    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return

    print(f"Style: {result['style']}")
    print(f"Matched packs: {', '.join(result['matched_packs']) if result['matched_packs'] else 'none'}")
    if result["keywords"]:
        print(f"Keywords: {', '.join(result['keywords'])}")
    print("Queries:")
    for item in result["queries"]:
        print(f"- {item['query']}  [{item['reason']}]")


if __name__ == "__main__":
    main()
