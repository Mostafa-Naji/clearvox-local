const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
let selectedFile = null;
let previewUrl = null;

const fileInput = $("#fileInput");
const dropZone = $("#dropZone");
const selectedFileBox = $("#selectedFile");
const consent = $("#consent");
const enhanceButton = $("#enhanceButton");
const formError = $("#formError");

function formatBytes(bytes = 0) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** i).toFixed(i ? 1 : 0)} ${units[i]}`;
}
function formatDuration(seconds = 0) {
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60).toString().padStart(2, "0");
  return `${m}:${s}`;
}
function showError(message = "") {
  formError.textContent = message;
  formError.classList.toggle("hidden", !message);
}
function updateEnhanceState() {
  enhanceButton.disabled = !(selectedFile && consent.checked);
}
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("clearvox-theme", theme);
}
setTheme(localStorage.getItem("clearvox-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
$("#themeToggle").addEventListener("click", () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));

async function getVideoDuration(file) {
  return new Promise((resolve, reject) => {
    const video = document.createElement("video");
    const url = URL.createObjectURL(file);
    video.preload = "metadata";
    video.onloadedmetadata = () => { const d = video.duration; URL.revokeObjectURL(url); resolve(d); };
    video.onerror = () => { URL.revokeObjectURL(url); reject(new Error("Could not read this video.")); };
    video.src = url;
  });
}
async function selectFile(file) {
  showError();
  if (!file || !file.type.startsWith("video/")) return showError("Please choose a video file.");
  if (file.size > 64 * 1024 * 1024) return showError("Choose a clip under 64 MiB.");
  let duration;
  try { duration = await getVideoDuration(file); } catch (error) { return showError(error.message); }
  if (!Number.isFinite(duration) || duration <= 0) return showError("The video duration could not be read.");
  if (duration > 90) return showError("Video must be 90 seconds or less.");
  selectedFile = file;
  selectedFile.duration = duration;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = URL.createObjectURL(file);
  $("#filePreview").src = previewUrl;
  $("#fileName").textContent = file.name;
  $("#fileDetails").textContent = `${formatDuration(duration)} · ${formatBytes(file.size)}`;
  dropZone.classList.add("hidden");
  selectedFileBox.classList.remove("hidden");
  updateEnhanceState();
}
function clearSelection() {
  selectedFile = null;
  fileInput.value = "";
  consent.checked = false;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = null;
  selectedFileBox.classList.add("hidden");
  dropZone.classList.remove("hidden");
  updateEnhanceState();
  showError();
}
fileInput.addEventListener("change", () => selectFile(fileInput.files[0]));
$("#removeFile").addEventListener("click", clearSelection);
consent.addEventListener("change", updateEnhanceState);
["dragenter", "dragover"].forEach((name) => dropZone.addEventListener(name, (event) => { event.preventDefault(); dropZone.classList.add("dragover"); }));
["dragleave", "drop"].forEach((name) => dropZone.addEventListener(name, (event) => { event.preventDefault(); dropZone.classList.remove("dragover"); }));
dropZone.addEventListener("drop", (event) => selectFile(event.dataTransfer.files[0]));
$$('.choice-card input').forEach((input) => input.addEventListener("change", () => {
  $$('.choice-card').forEach((card) => card.classList.toggle("active", card.contains(document.querySelector('input[name="preset"]:checked'))));
}));

const results = [];
function resetResults() {
  for (const url of results) URL.revokeObjectURL(url);
  results.length = 0;
  $("#downloadList").replaceChildren();
  $("#comparisonPlayer").removeAttribute("src"); $("#comparisonPlayer").load();
  $("#processedVideo").removeAttribute("src");
  $("#processedVideo").load();
  $("#resultCard").classList.add("hidden");
  $("#howCard").classList.remove("hidden");
}
$("#newVideoButton").onclick = () => { resetResults(); clearSelection(); };
$("#removeFile").addEventListener("click", resetResults);

enhanceButton.onclick = async () => {
  if (!selectedFile || !consent.checked || enhanceButton.disabled) return;
  resetResults();
  showError();
  const card = $(".upload-card");
  const mode = $('input[name="output"]:checked').value;
  const preset = $('input[name="preset"]:checked').value;
  const file = selectedFile;
  card.inert = true;
  card.setAttribute("aria-busy","true");
  enhanceButton.disabled = true;
  $("#processingCard").classList.remove("hidden");
  $("#howCard").classList.add("hidden");
  try {
    for (const output of mode === "both" ? ["audio","video"] : [mode]) {
      $("#processingStep").textContent = "Preparing " + output + "…";
      const response = await fetch("/enhance?" + new URLSearchParams({preset, output}), {
        method:"POST", body:file, headers:{"Content-Type":"application/octet-stream"}
      });
      if (!response.ok) throw Error((await response.json()).detail);
      const url = URL.createObjectURL(await response.blob());
      results.push(url);
      const link = document.createElement("a");
      link.href = url;
      link.download = output === "video" ? "clearvox.mp4" : "clearvox.mp3";
      link.textContent = "Download " + link.download + " ↓";
      link.className = "download-item";
      $("#downloadList").append(link);
      if (output === "video") $("#processedVideo").src = url;
      else $("#comparisonPlayer").src = url;
      $("#resultCard").classList.remove("hidden");
      $("#videoResult").classList.toggle("hidden", !$("#processedVideo").hasAttribute("src"));
      $("#comparisonBox").classList.toggle("hidden", mode === "video");
      $$("[data-source]").forEach(b => b.classList.toggle("active", b.dataset.source === "after"));
    }
  } catch (error) {
    showError(error.message);
    if (!results.length) $("#howCard").classList.remove("hidden");
  } finally {
    card.inert = false;
    card.removeAttribute("aria-busy");
    $("#processingCard").classList.add("hidden");
    updateEnhanceState();
  }
};
$$("[data-source]").forEach(button => button.onclick = () => {
  const player = $("#comparisonPlayer");
  player.src = button.dataset.source === "before" ? previewUrl : results[0];
  $$("[data-source]").forEach(b => b.classList.toggle("active", b === button));
});
