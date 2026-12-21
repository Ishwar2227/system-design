# System Design — Hands-On Learning Projects

Welcome! This repository is a collection of small, practical, locally runnable projects built from scratch to understand **how real-world software systems work at scale**—explained in simple, beginner-friendly language.

---

## Projects in This Repository

| # | Project | Folder | What You Learn |
| :--- | :--- | :--- | :--- |
| 1 | **Mini Video Streaming System (HLS + ABR)** | [`mini-video-streaming/`](./mini-video-streaming) | How YouTube & Netflix transcode videos, split them into chunks, and automatically adjust video quality to match internet speed. |

---

# Project 1: Mini Video Streaming System (HLS + Adaptive Bitrate Streaming)

Have you ever wondered why a YouTube or Netflix video starts playing in 1–2 seconds—even if it is a 2-hour movie—and automatically drops from crisp HD to blurrier video when your Wi-Fi gets weak instead of freezing completely?

This mini project builds a working local version of that exact system on your PC using **Python**, **FFmpeg**, **HTML/CSS/JavaScript**, and **HLS.js**.

---

## 1. How It Works (In Simple Words)

If a website tried to send you one giant `movie.mp4` file all at once:
1. You would wait a long time before playback could even start.
2. If you closed the tab after 10 seconds, gigabytes of data would be wasted.
3. If your internet slowed down halfway through, the video could not switch to a smaller, faster quality.

**How real streaming platforms solve this:**
1. **Create multiple versions:** Before anyone watches the video, the server creates several quality copies (`360p`, `480p`, `720p`, `1080p`).
2. **Chop each version into tiny pieces:** Instead of one big file, each quality is sliced into small **10-second video chunks** (`.ts` files).
3. **Create playlists (maps):**
   - Each quality gets its own **Media Playlist** (`playlist.m3u8`) listing its 10-second chunks in order.
   - One **Master Playlist** (`master.m3u8`) acts like a **menu** listing all available qualities and how much internet speed each one needs.
4. **Stream chunk by chunk:** Your browser reads the menu (`master.m3u8`), measures how fast chunks download, and automatically picks the best quality for your current internet speed (**Adaptive Bitrate Streaming**).

---

## 2. System Architecture

```text
  [1] Raw Input Video (videos/sample.mp4)
               │
               ▼
  [2] Processing Pipeline (scripts/process_video.py + FFmpeg)
       ├── Detects original size (never upscales)
       ├── Transcodes into 360p, 480p, 720p, 1080p
       └── Splits each quality into ~10s .ts segments
               │
               ▼
  [3] Processed Storage (output/)
       ├── master.m3u8            <-- "Menu" of all qualities
       ├── 360p/playlist.m3u8     <-- Chunk list + segments/*.ts
       ├── 480p/playlist.m3u8
       ├── 720p/playlist.m3u8
       └── 1080p/playlist.m3u8
               │
               ▼
  [4] Origin HTTP Server (backend/server.py)
       └── Serves UI + playlists + .ts chunks with correct MIME types
               │
               ▼
  [5] Browser Video Player (frontend/ + HLS.js)
       └── Measures bandwidth & buffer -> switches quality live!
```

---

## 3. Key Concepts Explained Simply

| Concept | Simple Meaning & Real-World Analogy |
| :--- | :--- |
| **Encoding & Transcoding** | **Encoding** compresses raw camera frames into a compact format like H.264. **Transcoding** converts an existing video (`sample.mp4`) into smaller sizes and bitrates (`360p`–`1080p`). |
| **Resolution vs. Bitrate** | **Resolution** is the pixel grid (`1920×1080` is sharper than `640×360`). **Bitrate** is how much data per second (`800 kbps` vs `5000 kbps`) is used to paint that picture. |
| **No Upscaling** | Stretching a `480p` video into `1080p` cannot add missing detail—it only wastes bandwidth. Our script checks the input height first and skips tiers higher than the original video. |
| **HLS (HTTP Live Streaming)** | A streaming protocol created by Apple that delivers video as small `.ts` files and `.m3u8` text playlists over normal HTTP web servers. |
| **Master vs. Media Playlist** | **Master (`master.m3u8`)** = the restaurant menu showing all quality options and bandwidth requirements. **Media (`playlist.m3u8`)** = the ordered list of 10-second chunks for one specific quality. |
| **Aligned Keyframes** | Every 10-second chunk starts with a full independent frame (keyframe) at the exact same timestamp across all qualities, so switching from `1080p` chunk #1 to `360p` chunk #2 happens smoothly without glitching. |
| **Adaptive Bitrate (ABR)** | The player measures how quickly the last chunk downloaded. Fast Wi-Fi → steps up to `1080p`; slow mobile data → drops down to `360p` so the video keeps playing instead of buffering. |
| **Origin Server & CDN** | Here, `backend/server.py` is the **Origin Server** (source of truth). At Netflix/YouTube scale, **CDNs (Content Delivery Networks)** cache these static `.ts` chunks in servers near every city so millions of viewers don't overload the Origin Server. |

---

## 4. Folder Structure

```text
mini-video-streaming/
├── videos/
│   └── sample.mp4               # Raw input video (not pushed to Git due to 100 MB limit)
├── output/                      # Generated HLS files (created when you run process_video.py)
│   ├── master.m3u8              # Master playlist linking all quality tiers
│   ├── 360p/                    # playlist.m3u8 + segments/segment_000.ts ..
│   ├── 480p/
│   ├── 720p/
│   └── 1080p/
├── scripts/
│   └── process_video.py         # Inspects input video & runs FFmpeg transcoding/segmentation
├── backend/
│   └── server.py                # Python ThreadingHTTPServer serving frontend + HLS files
├── frontend/
│   ├── index.html               # Web player layout
│   ├── style.css                # Responsive dark theme UI
│   └── player.js                # HLS.js integration, live bandwidth/buffer stats & segment log
├── requirements.txt             # Zero third-party Python dependencies (standard library only)
└── README.md
```

---

## 5. How to Run Locally (Windows PowerShell)

### Prerequisites
1. **Python 3.10+** (`python --version`)
2. **FFmpeg & FFprobe** (`ffmpeg -version` and `ffprobe -version`)
   - On Windows, you can install FFmpeg via WinGet: `winget install Gyan.FFmpeg.Shared`
   - After installing, restart PowerShell (or refresh `PATH`) so `ffmpeg` is recognized.

### Step 1: Enter the project folder
```powershell
cd "mini-video-streaming"
```

### Step 2: Add or generate a sample MP4 video
*(Large `.mp4` files are excluded from Git by `.gitignore`, so create one locally first.)*

- **Option A — Generate a 60-second, 1080p test video with FFmpeg:**
  ```powershell
  ffmpeg -f lavfi -i "testsrc2=size=1920x1080:rate=30" -f lavfi -i "sine=frequency=440:beep_factor=4:sample_rate=44100" -t 60 -c:v libx264 -preset ultrafast -pix_fmt yuv420p -c:a aac -y "videos\sample.mp4"
  ```
- **Option B — Use your own video:** Copy any `.mp4` file to `mini-video-streaming\videos\sample.mp4`.

### Step 3: Transcode & segment the video into HLS
```powershell
python scripts\process_video.py
```
This probes `videos\sample.mp4`, builds all eligible qualities up to the video's original resolution, splits each into ~10s `.ts` chunks, and generates `output\master.m3u8`.

### Step 4: Start the Python HTTP Origin Server
```powershell
python backend\server.py
```

### Step 5: Watch in your browser
Open **http://127.0.0.1:8000** in Chrome or Edge and press **Play**.

---

## 6. How to Test Adaptive Bitrate Streaming (Network Throttling Experiment)

You can watch the player adapt to slow internet right on your own PC:

1. Open **http://127.0.0.1:8000** in Chrome or Edge.
2. Press **`F12`** to open **Developer Tools** → click the **Network** tab.
3. Keep **Quality Selector** on **Auto (Adaptive Bitrate)** and Network throttling on **No throttling**.
4. Click **Play** — watch the **Live Streaming Activity** log climb to **720p / 1080p**.
5. Change Network throttling to **Slow 3G** (or **Fast 3G**):
   - You will see **Est. Bandwidth** drop and HLS.js automatically switch down to **480p** or **360p** on upcoming chunks so playback keeps running instead of stalling.
6. Switch throttling back to **No throttling** (or click **Reload Stream**):
   - As download speed recovers, the player climbs back up to **720p / 1080p**.
7. Try picking a fixed quality from **Quality Selector** to test **Manual mode** vs. **Auto (ABR)**.

---

## 7. Common Issues & Solutions

| Problem | Cause | Fix |
| :--- | :--- | :--- |
| `'ffmpeg' is not recognized` | Terminal opened before FFmpeg was installed via `winget`. | Restart PowerShell/VS Code, or refresh `PATH` in the current window. |
| Browser fails to load stream | `.m3u8` or `.ts` served with wrong MIME type. | Already handled in `backend/server.py` (`application/vnd.apple.mpegurl` and `video/mp2t`). |
| Quality doesn't drop immediately on Slow 3G | Already-downloaded 10s segments sit in the player's buffer. | Wait for the buffer to drain to the next chunk, or click **Reload Stream** after enabling Slow 3G. |
| `git push` rejected (>100 MB error) | Video binaries (`*.mp4`) exceed GitHub's 100 MB file limit. | Keep `*.mp4`, `*.ts`, `*.m3u8`, and `output/` inside `.gitignore`. |

---

## 8. System Design Interview Summary

> *"To stream video reliably over unpredictable networks, we separate **offline transcoding** from **online delivery**. An ingestion worker uses FFmpeg to transcode each uploaded MP4 (without upscaling) into multiple bitrate/resolution tiers (`360p`–`1080p`) with aligned keyframes, slices each tier into 10-second `.ts` segments, and writes media playlists plus a `master.m3u8` manifest. Because chunks are small, immutable HTTP files, an Origin Server can serve them directly and scale horizontally behind CDN edge caches. On the client, an HLS.js player estimates network throughput after each chunk download and dynamically chooses the highest sustainable bitrate without causing buffering stalls."*
