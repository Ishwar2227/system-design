"""
Video Processing & HLS Segmentation Pipeline
--------------------------------------------
Takes a source MP4 video (videos/sample.mp4), inspects its original resolution
using ffprobe (to avoid upscaling), transcodes it into multiple quality levels
(360p, 480p, 720p, 1080p) using FFmpeg, splits each quality into ~10-second
HLS (.ts) segments with individual media playlists (.m3u8), and generates
a master.m3u8 playlist for Adaptive Bitrate Streaming (ABR).
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

# Project paths (resolved relative to this script's parent directory)
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_VIDEO = BASE_DIR / "videos" / "sample.mp4"
OUTPUT_DIR = BASE_DIR / "output"

# Target Adaptive Bitrate (ABR) ladder: lowest to highest quality
QUALITY_LADDER = [
    {
        "name": "360p",
        "height": 360,
        "video_bitrate": "800k",
        "maxrate": "856k",
        "bufsize": "1200k",
        "audio_bitrate": "96k",
        "bandwidth": 896_000,
    },
    {
        "name": "480p",
        "height": 480,
        "video_bitrate": "1400k",
        "maxrate": "1498k",
        "bufsize": "2100k",
        "audio_bitrate": "128k",
        "bandwidth": 1_528_000,
    },
    {
        "name": "720p",
        "height": 720,
        "video_bitrate": "2800k",
        "maxrate": "2996k",
        "bufsize": "4200k",
        "audio_bitrate": "128k",
        "bandwidth": 2_928_000,
    },
    {
        "name": "1080p",
        "height": 1080,
        "video_bitrate": "5000k",
        "maxrate": "5350k",
        "bufsize": "7500k",
        "audio_bitrate": "192k",
        "bandwidth": 5_192_000,
    },
]

SEGMENT_DURATION_SECONDS = 10


def check_dependencies() -> None:
    """Verify ffmpeg and ffprobe are reachable on PATH."""
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            print(f"[ERROR] '{tool}' was not found on PATH.")
            print("Refresh PATH or restart PowerShell after installing FFmpeg.")
            sys.exit(1)


def probe_video(video_path: Path) -> dict:
    """Use ffprobe to inspect video dimensions, duration, and audio presence."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    metadata = json.loads(result.stdout)

    video_stream = next(
        (s for s in metadata.get("streams", []) if s.get("codec_type") == "video"),
        None,
    )
    if video_stream is None:
        raise RuntimeError(f"No video stream found inside {video_path}")

    has_audio = any(
        s.get("codec_type") == "audio" for s in metadata.get("streams", [])
    )
    duration = float(metadata.get("format", {}).get("duration", 0))

    return {
        "width": int(video_stream["width"]),
        "height": int(video_stream["height"]),
        "has_audio": has_audio,
        "duration": duration,
    }


def even_dimension(value: float) -> int:
    """Round a dimension to the nearest even integer (required by H.264 yuv420p)."""
    rounded = int(round(value))
    return rounded if rounded % 2 == 0 else rounded - 1


def select_renditions(source_height: int) -> list[dict]:
    """
    Pick only resolutions <= source_height so we never upscale.
    If the input is smaller than 360p, fall back to a single original-height tier.
    """
    eligible = [q for q in QUALITY_LADDER if q["height"] <= source_height]
    if eligible:
        return eligible

    return [
        {
            "name": f"{source_height}p",
            "height": even_dimension(source_height),
            "video_bitrate": "600k",
            "maxrate": "650k",
            "bufsize": "900k",
            "audio_bitrate": "96k",
            "bandwidth": 696_000,
        }
    ]


def transcode_and_segment(
    input_path: Path,
    rendition: dict,
    has_audio: bool,
    source_width: int,
    source_height: int,
) -> tuple[int, int]:
    """Transcode input video to a specific rendition and split into HLS segments."""
    tier_dir = OUTPUT_DIR / rendition["name"]
    segments_dir = tier_dir / "segments"
    segments_dir.mkdir(parents=True, exist_ok=True)

    playlist_path = tier_dir / "playlist.m3u8"
    segment_pattern = segments_dir / "segment_%03d.ts"

    target_height = rendition["height"]
    target_width = even_dimension(source_width * (target_height / source_height))

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        # Scale height while preserving aspect ratio (width divisible by 2)
        "-vf",
        f"scale=-2:{target_height}",
        # Video codec & bitrate control (H.264 for broad browser compatibility)
        "-c:v",
        "libx264",
        "-profile:v",
        "main",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-b:v",
        rendition["video_bitrate"],
        "-maxrate",
        rendition["maxrate"],
        "-bufsize",
        rendition["bufsize"],
        # Force keyframes every SEGMENT_DURATION_SECONDS so all qualities align cleanly
        "-force_key_frames",
        f"expr:gte(t,n_forced*{SEGMENT_DURATION_SECONDS})",
        "-sc_threshold",
        "0",
    ]

    if has_audio:
        cmd.extend(
            [
                "-c:a",
                "aac",
                "-b:a",
                rendition["audio_bitrate"],
                "-ar",
                "44100",
            ]
        )
    else:
        cmd.append("-an")

    # HLS muxer options
    cmd.extend(
        [
            "-f",
            "hls",
            "-hls_time",
            str(SEGMENT_DURATION_SECONDS),
            "-hls_playlist_type",
            "vod",
            "-hls_list_size",
            "0",
            "-hls_base_url",
            "segments/",
            "-hls_segment_filename",
            str(segment_pattern),
            str(playlist_path),
        ]
    )

    print(
        f"\n[TRANSCODE] Generating {rendition['name']} "
        f"({target_width}x{target_height} @ {rendition['video_bitrate']})..."
    )
    subprocess.run(cmd, check=True)
    return target_width, target_height


def write_master_playlist(generated: list[tuple[dict, int, int]]) -> Path:
    """Create master.m3u8 pointing to every generated quality playlist."""
    master_path = OUTPUT_DIR / "master.m3u8"
    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:3",
    ]
    for rendition, width, height in generated:
        lines.append(
            f"#EXT-X-STREAM-INF:BANDWIDTH={rendition['bandwidth']},"
            f"RESOLUTION={width}x{height}"
        )
        lines.append(f"{rendition['name']}/playlist.m3u8")

    master_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return master_path


def main() -> None:
    check_dependencies()

    if not INPUT_VIDEO.exists():
        print(f"[ERROR] Input video not found at: {INPUT_VIDEO}")
        print("Place an MP4 file at videos/sample.mp4 and re-run.")
        sys.exit(1)

    # Clean old output artifacts before generating fresh playlists and segments
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    info = probe_video(INPUT_VIDEO)
    print(
        f"[INFO] Source video: {info['width']}x{info['height']} "
        f"| Duration: {info['duration']:.2f}s | Audio: {info['has_audio']}"
    )

    renditions = select_renditions(info["height"])
    print(
        "[INFO] Selected quality tiers (no upscaling): "
        + ", ".join(r["name"] for r in renditions)
    )

    generated: list[tuple[dict, int, int]] = []
    for rendition in renditions:
        w, h = transcode_and_segment(
            INPUT_VIDEO,
            rendition,
            info["has_audio"],
            info["width"],
            info["height"],
        )
        generated.append((rendition, w, h))

    master_path = write_master_playlist(generated)
    print(f"\n[DONE] Master playlist created at: {master_path}")


if __name__ == "__main__":
    main()
