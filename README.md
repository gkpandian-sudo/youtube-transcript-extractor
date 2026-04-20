# YouTube Transcript Extractor

A Python command-line tool that extracts transcripts from a YouTube **playlist** or a **single video** and saves each one as a clean, numbered `.txt` file alongside a `_summary.json` index.

---

## Features

- Supports full playlists and individual video URLs
- Prefers manually created transcripts; falls back to auto-generated ones
- Multi-language support with priority ordering
- Safe filenames across Windows, macOS, and Linux
- Generates a `_summary.json` index of all results (including skipped videos)
- Clean CLI with `--output` and `--languages` flags

---

## Requirements

- Python 3.10+
- Dependencies listed in `requirements.txt`

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/youtube-transcript-extractor.git
cd youtube-transcript-extractor

# 2. (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Usage

```
python extract_transcripts.py <url> [options]
```

### Arguments

| Argument | Description |
|---|---|
| `url` | YouTube playlist URL or single video URL |
| `--output DIR` / `-o DIR` | Output directory (default: `./transcripts`) |
| `--languages LANG ...` / `-l` | Language codes in priority order (default: `en`) |
| `--single` / `-s` | Force single-video mode even if the URL contains a playlist ID |

### Examples

```bash
# Extract all videos from a playlist
python extract_transcripts.py "https://www.youtube.com/playlist?list=PL..."

# Playlist URL that also contains a video ID (both work)
python extract_transcripts.py "https://www.youtube.com/watch?v=abc123&list=PL..."

# Single video
python extract_transcripts.py "https://www.youtube.com/watch?v=abc123"

# Custom output folder
python extract_transcripts.py "https://..." --output ./my_transcripts

# Try English first, then Spanish, then French
python extract_transcripts.py "https://..." --languages en es fr

# Force single-video mode on a URL that has a playlist parameter
python extract_transcripts.py "https://www.youtube.com/watch?v=abc123&list=PL..." --single
```

---

## Output

Running the tool creates the output directory (default: `transcripts/`) with one `.txt` file per video and a summary index:

```
transcripts/
├── 01_Video Title Here.txt
├── 02_Another Video Title.txt
├── ...
└── _summary.json
```

### Individual transcript file format

```
Title: Video Title Here
Video ID: abc123xyz
URL: https://www.youtube.com/watch?v=abc123xyz
------------------------------------------------------------

Full transcript text as a single continuous block of text...
```

### `_summary.json` format

```json
[
  {
    "id": "abc123xyz",
    "title": "Video Title Here",
    "status": "ok",
    "file": "01_Video Title Here.txt"
  },
  {
    "id": "def456uvw",
    "title": "Video With No Captions",
    "status": "no_transcript"
  }
]
```

**Status values:**
- `ok` — transcript saved successfully
- `no_transcript` — video has no available transcript (disabled or not generated)

---

## How It Works

1. **Playlist discovery** — Uses `yt-dlp` to fetch all video IDs and titles from the playlist URL. Normalises the URL to the clean `playlist?list=` form to ensure all entries are returned.
2. **Transcript fetching** — Uses `youtube-transcript-api` to retrieve transcripts. Priority order:
   - Manually created transcript in the requested language(s)
   - Auto-generated transcript in the requested language(s)
   - Any available transcript (with a warning about the language)
3. **Saving** — Each transcript is written as a numbered `.txt` file with a header block. A `_summary.json` index is written at the end.

---

## Limitations

- Transcripts are only available when the video owner or YouTube has generated captions. Videos with disabled or unavailable captions are skipped.
- YouTube may rate-limit or block requests from certain IP addresses. If you encounter `RequestBlocked` or `IPBlocked` errors, refer to the [youtube-transcript-api documentation](https://github.com/jdepoix/youtube-transcript-api) for proxy options.
- Private or age-restricted videos cannot be accessed.

---

## Dependencies

| Package | Purpose |
|---|---|
| [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) | Fetches playlist metadata and video titles |
| [`youtube-transcript-api`](https://github.com/jdepoix/youtube-transcript-api) | Fetches transcript text for each video |

---

## License

MIT
