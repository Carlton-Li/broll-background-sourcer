---
name: broll-background-sourcer
description: Turn a narration, article, outline, subtitle draft, or keyword list into practical background-video search leads for weakly related B-roll. Use when Codex needs to help source stock-footage-style video backgrounds for text-heavy videos, commentary videos, documentary-style edits, faceless YouTube/Bilibili videos, or mood-driven montage editing from Chinese or English text.
---

# Broll Background Sourcer

Turn source text into reusable search queries, then use bundled scripts to search Pexels videos, rank the clips, and optionally download the best matches with metadata.

This skill is for "background cloth" footage, not exact storyboard matching. Prefer generic, emotionally aligned scenes over literal plot reconstruction.

## Workflow

1. Read the source text and identify broad themes, emotions, and visual metaphors.
2. Generate search queries with `scripts/generate_broll_queries.py`.
3. If `PEXELS_API_KEY` is available, run `scripts/find_broll_backgrounds.py` to search and rank video candidates.
4. Review `report.md` and `search-results.json`, then refine weak queries with [references/query-patterns.md](references/query-patterns.md).
5. If needed, rerun with a different `--style` or narrower duration range.

## Quick Start

Generate only the query plan:

```bash
python scripts/generate_broll_queries.py --text-file script.txt --style documentary --json
```

Run the full pipeline against Pexels:

```bash
python scripts/find_broll_backgrounds.py \
  --text-file script.txt \
  --style documentary \
  --output-dir broll-output
```

Download the top clips after ranking:

```bash
python scripts/find_broll_backgrounds.py \
  --text-file script.txt \
  --style cinematic \
  --output-dir broll-output \
  --download-top 5
```

## Inputs

- Chinese or English narration
- Paragraph summaries
- Article drafts
- Topic and mood keyword lists
- Subtitle exports after light cleanup

## Output Files

- `query-plan.json`: generated query packs and reasons
- `search-results.json`: ranked normalized Pexels results
- `report.md`: human-friendly shortlist for review
- `downloads/*.meta.json`: sidecar metadata for downloaded clips

## Pexels Search Notes

- `PEXELS_API_KEY` is required for video search and downloads.
- Without the API key, the skill still generates a reusable query plan.
- Prefer `landscape` orientation and clips roughly `6-18` seconds for general B-roll reuse.

## Query Refinement Rules

- Search for scenes, not arguments.
- Search for emotions through visual metaphors.
- Use broad footage categories first, then tighten only if the shortlist is noisy.
- When text is abstract, bias toward `city`, `office`, `crowd`, `rain`, `night`, `factory`, `surveillance`, and `nature` metaphors.

### scripts/
- `generate_broll_queries.py`: text -> themed search query plan
- `search_pexels_videos.py`: one query -> normalized Pexels JSON results
- `find_broll_backgrounds.py`: end-to-end pipeline with optional downloading

### references/
- `query-patterns.md`: fallback search phrasing when initial results are weak
