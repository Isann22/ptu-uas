const API_BASE_URL = "http://localhost:5002";

// ── MFCC state ────────────────────────────────────────────────────────────────
let currentMfccImage = null;
let mfccVisible = false;

// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  fetchSpeakers();
  document.getElementById("playBtn").addEventListener("click", generateAndPlay);
});

// ── Fetch speakers ────────────────────────────────────────────────────────────
async function fetchSpeakers() {
  const container = document.getElementById("speakerInputContainer");
  try {
    const response = await fetch(`${API_BASE_URL}/speakers`);
    if (!response.ok) throw new Error("Gagal mengambil data speaker");

    const data = await response.json();
    container.innerHTML = "";

    if (data.speakers && data.speakers.length > 0) {
      const labels = ["Laki-laki", "Perempuan"];

      data.speakers.forEach((speaker, index) => {
        const labelText = labels[index] || `Voice ${index + 1}`;

        const wrapper = document.createElement("div");
        wrapper.className = "form-check";

        const input = document.createElement("input");
        input.className = "form-check-input";
        input.type = "radio";
        input.name = "speakerRadio";
        input.id = `speaker_${index}`;
        input.value = speaker;
        if (index === 0) input.checked = true;

        const label = document.createElement("label");
        label.className = "form-check-label";
        label.htmlFor = `speaker_${index}`;
        label.textContent = labelText;

        wrapper.appendChild(input);
        wrapper.appendChild(label);
        container.appendChild(wrapper);
      });
    } else {
      container.innerHTML =
        '<span class="text-danger small">Tidak ada speaker</span>';
    }
  } catch (error) {
    console.error("Error fetching speakers:", error);
    container.innerHTML =
      '<span class="text-danger small">Gagal memuat speaker</span>';
  }
}

// ── Generate & Play ───────────────────────────────────────────────────────────
async function generateAndPlay() {
  const text = document.getElementById("textInput").value.trim();
  const speed = parseFloat(document.getElementById("speedInput").value);
  const speakerEl = document.querySelector(
    'input[name="speakerRadio"]:checked',
  );
  const speaker = speakerEl ? speakerEl.value : null;

  const playBtn = document.getElementById("playBtn");
  const btnText = document.getElementById("btnText");
  const btnLoader = document.getElementById("btnLoader");
  const statusText = document.getElementById("statusText");
  const emptyState = document.getElementById("emptyState");
  const audioResult = document.getElementById("audioResult");
  const audioPlayerContainer = document.getElementById("audioPlayerContainer");
  const downloadBtn = document.getElementById("downloadBtn");
  const mfccBtn = document.getElementById("mfccBtn");

  if (!text) {
    alert("Teks tidak boleh kosong!");
    return;
  }
  if (!speaker) {
    alert("Silakan pilih speaker terlebih dahulu!");
    return;
  }

  // Loading state
  playBtn.disabled = true;
  btnText.textContent = "Memproses...";
  btnLoader.classList.remove("d-none");
  statusText.textContent = "";

  try {
    const response = await fetch(`${API_BASE_URL}/synthesize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, speaker_id: speaker, format: "base64" }),
    });

    const data = await response.json();

    if (response.ok && data.success) {
      // Reset MFCC state
      currentMfccImage = null;
      mfccVisible = false;
      hideMfccPanel();

      // Audio
      const audioUrl = `data:${data.mime_type};base64,${data.audio_base64}`;
      audioPlayerContainer.innerHTML = "";
      const audioPlayer = document.createElement("audio");
      audioPlayer.controls = true;
      audioPlayer.src = audioUrl;
      audioPlayer.preservesPitch = true;
      audioPlayer.playbackRate = speed;
      audioPlayerContainer.appendChild(audioPlayer);
      audioPlayer.play();

      // Download button
      downloadBtn.href = audioUrl;
      downloadBtn.download = `tts_${speaker}_${Date.now()}.wav`;
      downloadBtn.classList.remove("d-none");

      // MFCC button
      if (data.mfcc_available && data.mfcc_image) {
        currentMfccImage = data.mfcc_image;
        mfccBtn.classList.remove("d-none");
      } else {
        mfccBtn.classList.add("d-none");
      }

      // Show result panel, hide empty state
      emptyState.style.display = "none";
      audioResult.classList.remove("d-none");

      const dur = data.audio_length ? data.audio_length.toFixed(1) : "?";
    } else {
      const errorMsg = data.error || "Gagal memproses.";
      statusText.textContent = `Gagal: ${errorMsg}`;
      statusText.style.color = "#ef4444";
    }
  } catch (error) {
    console.error("Error:", error);
    statusText.textContent = "Gagal terhubung ke server.";
    statusText.style.color = "#ef4444";
    alert("Gagal terhubung ke server. Pastikan server API sudah berjalan.");
  } finally {
    playBtn.disabled = false;
    btnText.textContent = "Generate Suara";
    btnLoader.classList.add("d-none");
  }
}

// ── MFCC helpers ──────────────────────────────────────────────────────────────

function toggleMFCC() {
  const panel = document.getElementById("mfccPanel");
  const btnText = document.getElementById("mfccBtnText");
  const mfccImage = document.getElementById("mfccImage");
  const mfccBtn = document.getElementById("mfccBtn");

  if (!currentMfccImage) return;

  if (mfccVisible) {
    panel.classList.add("mfcc-hiding");
    panel.addEventListener(
      "animationend",
      () => {
        panel.classList.add("d-none");
        panel.classList.remove("mfcc-hiding");
      },
      { once: true },
    );

    mfccVisible = false;
    btnText.textContent = "MFCC";
    mfccBtn.classList.remove("active");
  } else {
    mfccImage.src = `data:image/png;base64,${currentMfccImage}`;

    panel.classList.remove("d-none");
    panel.classList.add("mfcc-showing");
    panel.addEventListener(
      "animationend",
      () => {
        panel.classList.remove("mfcc-showing");
      },
      { once: true },
    );

    mfccVisible = true;
    btnText.textContent = "Tutup MFCC";
    mfccBtn.classList.add("active");
  }
}

function hideMfccPanel() {
  const panel = document.getElementById("mfccPanel");
  const mfccImage = document.getElementById("mfccImage");
  const btnText = document.getElementById("mfccBtnText");
  const mfccBtn = document.getElementById("mfccBtn");

  if (panel) {
    panel.classList.add("d-none");
    panel.classList.remove("mfcc-showing", "mfcc-hiding");
  }
  if (mfccImage) {
    mfccImage.src = "";
  }
  if (btnText) {
    btnText.textContent = "MFCC";
  }
  if (mfccBtn) {
    mfccBtn.classList.remove("active", "d-none");
    mfccBtn.classList.add("d-none");
  }
}
