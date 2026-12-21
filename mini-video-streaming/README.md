# Mini Video Streaming System (HLS + Adaptive Bitrate Streaming)

A beginner-friendly, local video streaming lab demonstrating how platforms like YouTube and Netflix transcode, segment, and adaptively stream video over HTTP.

## Project Structure

```text
mini-video-streaming/
├── videos/
│   └── sample.mp4               # Raw input MP4 video
├── output/
│   ├── master.m3u8              # Master playlist listing all quality tiers
│   ├── 360p/
│   │   ├── playlist.m3u8        # Media playlist for 360p
│   │   └── segments/            # ~10-second .ts chunks
│   ├── 480p/
│   ├── 720p/
│   └── 1080p/
├── frontend/
│   ├── index.html               # Player page
│   ├── style.css                # Responsive dark UI
│   └── player.js                # HLS.js player + ABR & segment telemetry
├── backend/
│   └── server.py                # Python ThreadingHTTPServer (Origin Server)
├── scripts/
│   └── process_video.py         # FFmpeg transcoding + HLS segmentation pipeline
├── requirements.txt
└── README.md
```

## Prerequisites

- **Python 3.10+** (`python --version`)
- **FFmpeg & FFprobe** (`ffmpeg -version`, `ffprobe -version`)

## How to Run (PowerShell)

1. Navigate to the project folder:
   ```powershell
   cd "D:\System design\mini-video-streaming"
   ```

2. Process `videos\sample.mp4` into multi-resolution HLS streams:
   ```powershell
   python scripts\process_video.py
   ```

3. Start the local Python Origin Server:
   ```powershell
   python backend\server.py
   ```

4. Open **http://127.0.0.1:8000** in Chrome or Edge.

## Network Throttling Experiment

1. Open **Chrome DevTools** (`F12`) → **Network** tab.
2. Play the video with **No throttling** (it adapts up to **1080p**).
3. Switch throttling to **Slow 3G** or **Fast 3G** and watch the **Live Streaming Activity** log drop down to **360p / 480p** to prevent buffering stalls.
4. Switch back to **No throttling** and watch HLS.js climb back up to **720p / 1080p**!
