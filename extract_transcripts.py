"""
YouTube Playlist / Video Transcript Extractor
----------------------------------------------
Extracts transcripts from a YouTube playlist or single video and saves each
as a numbered .txt file, plus a _summary.json index.

Usage:
    python extract_transcripts.py <url> [options]

Examples:
    # Full playlist
    python extract_transcripts.py "https://www.youtube.com/playlist?list=PL..."

    # Playlist URL that also contains a video ID
    python extract_transcripts.py "https://www.youtube.com/watch?v=abc&list=PL..."

    # Single video
    python extract_transcripts.py "https://www.youtube.com/watch?v=abc123"

    # Custom output directory and language preference
    python extract_transcripts.py "https://..." --output ./my_transcripts --languages en es fr
"""

import argparse
import json
import os
import re
import sys

import yt_dlp
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def sanitize_filename(name: str) -> str:
    """Remove characters that are invalid in file names across OS platforms."""
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()


def extract_playlist_id(url: str) -> str | None:
    """Return the playlist ID from a YouTube URL, or None if not present."""
    match = re.search(r"list=([A-Za-z0-9_-]+)", url)
    return match.group(1) if match else None


def extract_video_id(url: str) -> str | None:
    """Return a bare video ID from a YouTube URL, or None if not present."""
    match = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# Playlist / video discovery
# ---------------------------------------------------------------------------

def get_playlist_videos(playlist_url: str) -> list[tuple[str, str]]:
    """
    Return a list of (video_id, title) tuples for every video in the playlist.
    Normalises the URL to the clean playlist form so yt-dlp returns all entries.
    """
    playlist_id = extract_playlist_id(playlist_url)
    clean_url = (
        f"https://www.youtube.com/playlist?list={playlist_id}"
        if playlist_id
        else playlist_url
    )

    ydl_opts = {
        "quiet": True,
        "extract_flat": True,
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(clean_url, download=False)
        entries = info.get("entries", [])
        return [(e["id"], e.get("title", e["id"])) for e in entries if e and "id" in e]


def get_single_video(url: str) -> list[tuple[str, str]]:
    """
    Return a one-item list of (video_id, title) for a single video URL.
    Falls back to the raw ID as title if metadata fetch fails.
    """
    video_id = extract_video_id(url)
    if not video_id:
        print("Error: could not parse a video ID from the URL.", file=sys.stderr)
        sys.exit(1)

    ydl_opts = {"quiet": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get("title", video_id)
    except Exception:
        title = video_id

    return [(video_id, title)]


# ---------------------------------------------------------------------------
# Transcript fetching
# ---------------------------------------------------------------------------

def get_transcript(
    video_id: str, languages: list[str]
) -> list | None:
    """
    Fetch the transcript for a video.

    Priority:
      1. Manually created transcript in any of the requested languages
      2. Auto-generated transcript in any of the requested languages
      3. Any available transcript (falls back with a warning)

    Returns a list of FetchedTranscriptSnippet objects, or None if unavailable.
    """
    try:
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)

        # 1. Prefer manually created
        try:
            return transcript_list.find_manually_created_transcript(languages).fetch()
        except NoTranscriptFound:
            pass

        # 2. Auto-generated in requested languages
        try:
            return transcript_list.find_generated_transcript(languages).fetch()
        except NoTranscriptFound:
            pass

        # 3. Any available transcript (may not be in the requested language)
        for transcript in transcript_list:
            print(f"  Warning: falling back to '{transcript.language}' transcript.")
            return transcript.fetch()

    except TranscriptsDisabled:
        return None
    except NoTranscriptFound:
        return None
    except Exception as exc:
        print(f"  Error fetching transcript: {exc}")
        return None

    return None


def format_transcript(snippets) -> str:
    """Join snippet text into a single clean string."""
    parts = []
    for snippet in snippets:
        text = (
            snippet.text if hasattr(snippet, "text") else snippet.get("text", "")
        ).strip()
        if text:
            parts.append(text)
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def process_videos(
    videos: list[tuple[str, str]],
    out_dir: str,
    languages: list[str],
) -> list[dict]:
    """Download transcripts for each video and write .txt files."""
    os.makedirs(out_dir, exist_ok=True)
    summary = []

    for i, (vid_id, title) in enumerate(videos, 1):
        print(f"[{i}/{len(videos)}] {title} ({vid_id})")

        snippets = get_transcript(vid_id, languages)
        if snippets is None:
            print("  No transcript available — skipped.")
            summary.append({"id": vid_id, "title": title, "status": "no_transcript"})
            continue

        text = format_transcript(snippets)
        filename = f"{i:02d}_{sanitize_filename(title)}.txt"
        filepath = os.path.join(out_dir, filename)

        with open(filepath, "w", encoding="utf-8") as fh:
            fh.write(f"Title: {title}\n")
            fh.write(f"Video ID: {vid_id}\n")
            fh.write(f"URL: https://www.youtube.com/watch?v={vid_id}\n")
            fh.write("-" * 60 + "\n\n")
            fh.write(text)

        print(f"  Saved: {filename}")
        summary.append({"id": vid_id, "title": title, "status": "ok", "file": filename})

    return summary


def write_summary(summary: list[dict], out_dir: str) -> None:
    summary_path = os.path.join(out_dir, "_summary.json")
    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    print(f"Summary written to {summary_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract transcripts from a YouTube playlist or single video.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "url",
        help="YouTube playlist URL or single video URL",
    )
    parser.add_argument(
        "--output", "-o",
        default="transcripts",
        metavar="DIR",
        help="Directory to save transcript files (default: ./transcripts)",
    )
    parser.add_argument(
        "--languages", "-l",
        nargs="+",
        default=["en"],
        metavar="LANG",
        help=(
            "Language codes in priority order (default: en). "
            "Example: --languages en es fr"
        ),
    )
    parser.add_argument(
        "--single", "-s",
        action="store_true",
        help="Treat the URL as a single video even if it contains a playlist ID",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    url = args.url
    out_dir = args.output
    languages = args.languages

    # Resolve output dir relative to CWD (not script location) for flexibility
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(os.getcwd(), out_dir)

    # Decide: playlist or single video
    is_playlist = extract_playlist_id(url) is not None and not args.single

    if is_playlist:
        print("Fetching playlist info...")
        videos = get_playlist_videos(url)
        print(f"Found {len(videos)} videos.\n")
    else:
        print("Fetching single video info...")
        videos = get_single_video(url)
        print(f"Found 1 video.\n")

    if not videos:
        print("No videos found. Check the URL and try again.")
        sys.exit(1)

    summary = process_videos(videos, out_dir, languages)
    write_summary(summary, out_dir)

    ok = sum(1 for s in summary if s["status"] == "ok")
    skipped = len(summary) - ok
    print(f"\nDone. {ok} transcript(s) saved to '{out_dir}/', {skipped} skipped.")


if __name__ == "__main__":
    main()
