/**
 * HLS.js Adaptive Bitrate Player
 * ------------------------------
 * Loads /output/master.m3u8, displays available quality tiers,
 * monitors bandwidth estimates and buffer length, and logs segment
 * downloads + quality switches in real time.
 */

const MASTER_PLAYLIST_URL = "/output/master.m3u8";

const video = document.getElementById("videoPlayer");
const qualitySelect = document.getElementById("qualitySelect");
const reloadBtn = document.getElementById("reloadBtn");
const clearLogBtn = document.getElementById("clearLogBtn");

const statusValue = document.getElementById("statusValue");
const qualityValue = document.getElementById("qualityValue");
const bandwidthValue = document.getElementById("bandwidthValue");
const bufferValue = document.getElementById("bufferValue");
const modePill = document.getElementById("modePill");
const eventLog = document.getElementById("eventLog");

let hls = null;
let bufferTimer = null;

function addLog(message, type = "info") {
  const time = new Date().toLocaleTimeString();
  const li = document.createElement("li");
  li.className = type;
  li.textContent = `[${time}] ${message}`;
  eventLog.prepend(li);

  // Keep log lightweight
  while (eventLog.children.length > 60) {
    eventLog.removeChild(eventLog.lastChild);
  }
}

function formatMbps(bps) {
  if (!bps || Number.isNaN(bps)) return "--";
  return `${(bps / 1_000_000).toFixed(2)} Mbps`;
}

function levelLabel(level) {
  const kbps = Math.round(level.bitrate / 1000);
  return `${level.height}p (${kbps} kbps)`;
}

function updateQualityDisplay(levelIndex) {
  if (!hls || levelIndex < 0 || !hls.levels[levelIndex]) {
    qualityValue.textContent = "--";
    return;
  }
  const lvl = hls.levels[levelIndex];
  const mode = hls.autoLevelEnabled ? "Auto" : "Manual";
  qualityValue.textContent = `${lvl.height}p (${mode})`;
}

function updateBufferMetric() {
  if (!video.buffered || video.buffered.length === 0) {
    bufferValue.textContent = "0.0 s";
    return;
  }
  const currentTime = video.currentTime;
  let bufferedAhead = 0;
  for (let i = 0; i < video.buffered.length; i++) {
    if (video.buffered.start(i) <= currentTime && video.buffered.end(i) >= currentTime) {
      bufferedAhead = video.buffered.end(i) - currentTime;
      break;
    }
  }
  bufferValue.textContent = `${bufferedAhead.toFixed(1)} s`;

  if (hls && hls.bandwidthEstimate) {
    bandwidthValue.textContent = formatMbps(hls.bandwidthEstimate);
  }
}

function populateQualitySelector(levels) {
  qualitySelect.innerHTML = "";

  const autoOption = document.createElement("option");
  autoOption.value = "-1";
  autoOption.textContent = "Auto (Adaptive Bitrate)";
  qualitySelect.appendChild(autoOption);

  levels.forEach((lvl, index) => {
    const opt = document.createElement("option");
    opt.value = String(index);
    opt.textContent = levelLabel(lvl);
    qualitySelect.appendChild(opt);
  });

  qualitySelect.disabled = false;
  qualitySelect.value = "-1";
}

function initPlayer() {
  if (hls) {
    hls.destroy();
    hls = null;
  }
  if (bufferTimer) {
    clearInterval(bufferTimer);
  }

  statusValue.textContent = "Loading manifest...";
  qualityValue.textContent = "--";
  bandwidthValue.textContent = "--";
  qualitySelect.disabled = true;

  if (Hls.isSupported()) {
    hls = new Hls({
      // Start smoothly and allow quick ABR adaptation during experiments
      startLevel: -1,
      abrEwmaDefaultEstimate: 2_000_000,
    });

    hls.loadSource(MASTER_PLAYLIST_URL);
    hls.attachMedia(video);

    hls.on(Hls.Events.MANIFEST_PARSED, (_event, data) => {
      statusValue.textContent = "Ready to play";
      populateQualitySelector(data.levels);
      addLog(
        `Loaded master.m3u8 (${data.levels.length} quality levels: ` +
          data.levels.map((l) => `${l.height}p`).join(", ") +
          ")"
      );
    });

    hls.on(Hls.Events.LEVEL_SWITCHED, (_event, data) => {
      const lvl = hls.levels[data.level];
      updateQualityDisplay(data.level);
      addLog(
        `Switched quality -> ${levelLabel(lvl)} (Est. BW: ${formatMbps(
          hls.bandwidthEstimate
        )})`,
        "switch"
      );
    });

    hls.on(Hls.Events.FRAG_LOADED, (_event, data) => {
      const frag = data.frag;
      const lvl = hls.levels[frag.level];
      const bytesKB = data.frag.stats?.total
        ? Math.round(data.frag.stats.total / 1024)
        : "?";
      bandwidthValue.textContent = formatMbps(hls.bandwidthEstimate);
      addLog(
        `Fetched ${lvl ? lvl.height + "p" : ""} segment #${frag.sn} (${bytesKB} KB)`
      );
    });

    hls.on(Hls.Events.ERROR, (_event, data) => {
      addLog(`HLS error [${data.type}]: ${data.details}`, data.fatal ? "error" : "warn");
      if (data.fatal) {
        statusValue.textContent = `Error: ${data.details}`;
        if (data.type === Hls.ErrorTypes.NETWORK_ERROR) {
          hls.startLoad();
        } else if (data.type === Hls.ErrorTypes.MEDIA_ERROR) {
          hls.recoverMediaError();
        }
      }
    });

    bufferTimer = setInterval(updateBufferMetric, 500);
  } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
    // Fallback for Safari (native HLS support)
    video.src = MASTER_PLAYLIST_URL;
    statusValue.textContent = "Ready (Native HLS)";
    addLog("Using browser native HLS playback.");
  } else {
    statusValue.textContent = "HLS not supported";
    addLog("This browser does not support HLS or MSE.", "error");
  }
}

// Quality selector handler: -1 = Auto ABR, >=0 = lock to specific level
qualitySelect.addEventListener("change", () => {
  if (!hls) return;
  const selected = Number(qualitySelect.value);
  hls.currentLevel = selected;

  if (selected === -1) {
    modePill.textContent = "Mode: Auto (ABR)";
    modePill.classList.remove("manual");
    addLog("Switched back to Auto (Adaptive Bitrate)", "switch");
  } else {
    const lvl = hls.levels[selected];
    modePill.textContent = `Mode: Manual (${lvl.height}p)`;
    modePill.classList.add("manual");
    addLog(`Manual quality selected -> ${lvl.height}p`, "warn");
  }
  updateQualityDisplay(hls.currentLevel >= 0 ? hls.currentLevel : hls.loadLevel);
});

// HTML5 video playback status listeners
video.addEventListener("playing", () => {
  statusValue.textContent = "Playing";
});
video.addEventListener("pause", () => {
  if (!video.ended) statusValue.textContent = "Paused";
});
video.addEventListener("waiting", () => {
  statusValue.textContent = "Buffering...";
});
video.addEventListener("ended", () => {
  statusValue.textContent = "Ended";
});

reloadBtn.addEventListener("click", initPlayer);
clearLogBtn.addEventListener("click", () => {
  eventLog.innerHTML = "";
});

// Initialize on page load
initPlayer();
