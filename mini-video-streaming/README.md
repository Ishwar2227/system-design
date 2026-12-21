# Mini Video Streaming System (HLS + Adaptive Bitrate Streaming)

A beginner-friendly, local video streaming lab demonstrating how platforms like YouTube and Netflix transcode, segment, and adaptively stream video over HTTP.

## How It Works (Simple Overview)

Instead of downloading one giant `.mp4` file, streaming systems:
1. **Transcode** the uploaded video into multiple resolutions (`360p`, `480p`, `720p`, `1080p`) without upscaling past the original height.
2. **Segment** each quality into small **10-second `.ts` chunks** with aligned keyframes.
3. **Publish playlists**: one `playlist.m3u8` per quality and one `master.m3u8` "menu" listing all options and bandwidth requirements.
4. **Adapt live**: the browser player (**HLS.js**) measures how fast each chunk downloads and automatically switches between `360p` and `1080p` as network speed changes.

## Project Structure

```text
mini-video-streaming/
├── videos/
│   └── sample.mp4               # Raw input MP4 video (gitignored)
├── output/                      # Generated HLS playlists & segments (gitignored)
│   ├── master.m3u8              # Master playlist listing all quality tiers
│   ├── 360p/
│   │   ├── playlist.m3u8        # Media playlist for 360p
│   │   └── segments/            # ~10-second .ts chunks
│   ├── 480p/
│   ├── 720p/
│   └── 1080p/
├── frontend/
│   ├── index.html               # Player UI
│   ├── style.css                # Responsive dark styling
│   └── player.js                # HLS.js player + ABR & segment telemetry
├── backend/
│   └── server.py                # Python ThreadingHTTPServer (Origin Server)
├── scripts/
│   └── process_video.py         # FFmpeg transcoding + HLS segmentation pipeline
├── requirements.txt             # Python stdlib only (no pip install needed)
└── README.md
```

## Prerequisites

- **Python 3.10+** (`python --version`)
- **FFmpeg & FFprobe** (`ffmpeg -version`, `ffprobe -version`)

## How to Run (Windows PowerShell)

1. Navigate to the project folder:
   ```powershell
   cd "D:\System design\mini-video-streaming"
   ```

2. Add your own `videos\sample.mp4` **or** generate a 60-second 1080p test video with FFmpeg:
   ```powershell
   ffmpeg -f lavfi -i "testsrc2=size=1920x1080:rate=30" -f lavfi -i "sine=frequency=440:beep_factor=4:sample_rate=44100" -t 60 -c:v libx264 -preset ultrafast -pix_fmt yuv420p -c:a aac -y "videos\sample.mp4"
   ```

3. Process `videos\sample.mp4` into multi-resolution HLS streams:
   ```powershell
   python scripts\process_video.py
   ```

4. Start the local Python Origin Server:
   ```powershell
   python backend\server.py
   ```

5. Open **http://127.0.0.1:8000** in Chrome or Edge and press **Play**.

## Network Throttling Experiment

1. Open **Chrome DevTools** (`F12`) → **Network** tab.
2. Play the video with **No throttling** (adapts up to **1080p**).
3. Switch throttling to **Slow 3G** or **Fast 3G** and watch **Est. Bandwidth** drop and the **Live Streaming Activity** log switch down to **480p / 360p** to prevent buffering stalls.
4. Switch back to **No throttling** (or click **Reload Stream**) and watch HLS.js climb back up to **720p / 1080p**.
