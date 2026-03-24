# broll-background-sourcer

Turn a Chinese or English narration script into weakly related B-roll search leads, then search and download Pexels background footage automatically.

## What it does

- extracts reusable search queries from a script
- searches Pexels video results
- ranks clips for text-heavy commentary and documentary-style edits
- downloads the top clips with sidecar metadata

## Requirements

- Python 3.10+
- `curl`
- `PEXELS_API_KEY`

Set the API key on Windows:

```powershell
setx PEXELS_API_KEY "your-key"
```

Open a new terminal after setting it.

## Example

```powershell
python scripts\find_broll_backgrounds.py `
  --text-file script.txt `
  --style documentary `
  --output-dir broll-output `
  --download-top 5
```

## Output

- `query-plan.json`
- `search-results.json`
- `report.md`
- `downloads/*.mp4`
- `downloads/*.meta.json`

## Install into Codex

Copy this folder to:

```text
%USERPROFILE%\.codex\skills\broll-background-sourcer
```

Then restart Codex.
