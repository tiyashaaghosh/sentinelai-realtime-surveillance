const $ = (id) => document.getElementById(id);
const video = $("video");
let poller = null;

$("currentDate").textContent = new Date().toLocaleDateString(undefined, {weekday:"short", month:"short", day:"numeric", year:"numeric"});
function setRunning(running, status) {
  $("sideStatus").textContent = status;
  $("cameraMetric").textContent = running ? "Connected" : "Offline";
  $("headerStatus").textContent = running ? "MONITORING ACTIVE" : "SYSTEM OFFLINE";
  $("feedBadge").classList.toggle("active", running);
  $("feedBadge").innerHTML = running ? "<span></span> LIVE" : "<span></span> STANDBY";
  $("startBtn").disabled = running;
  $("stopBtn").disabled = !running;
  $("emptyState").style.display = running ? "none" : "flex";
  video.style.display = running ? "block" : "none";
  if (running) {
    video.src = "/video_feed?ts=" + Date.now();
    if (!poller) poller = setInterval(refreshStatus, 1500);
  } else {
    video.src = "";
    if (poller) { clearInterval(poller); poller = null; }
  }
}
async function post(url, body={}) {
  const response = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}
$("startBtn").addEventListener("click", async () => {
  $("startBtn").disabled = true;
  try {
    const result = await post("/api/start", {camera_index:$("cameraIndex").value});
    setRunning(true, result.status);
    refreshStatus();
  } catch (e) {
    setRunning(false, "Camera unavailable");
    alert(e.message + "\n\nAllow camera access to your terminal/Python app in macOS System Settings > Privacy & Security > Camera.");
  } finally { $("startBtn").disabled = false; }
});
$("stopBtn").addEventListener("click", async () => {
  try { const result = await post("/api/stop"); setRunning(false, result.status); refreshStatus(); }
  catch (e) { alert(e.message); }
});
async function updateSetting(key, value) {
  try { await post("/api/settings", {[key]:value}); refreshStatus(); }
  catch (e) { alert(e.message); }
}
$("nightToggle").addEventListener("change", e => updateSetting("night_vision", e.target.checked));
$("motionToggle").addEventListener("change", e => { $("motionMetric").textContent = e.target.checked ? "Enabled" : "Disabled"; updateSetting("motion_enabled", e.target.checked); });
$("alertsToggle").addEventListener("change", e => updateSetting("alerts_enabled", e.target.checked));

async function refreshStatus() {
  try {
    const data = await (await fetch("/api/status")).json();
    setRunning(data.running, data.status);
    $("nightMetric").textContent = data.night_vision ? "Enabled" : "Disabled";
    $("motionMetric").textContent = data.motion_enabled ? "Enabled" : "Disabled";
    $("nightToggle").checked = data.night_vision;
    $("motionToggle").checked = data.motion_enabled;
    $("alertsToggle").checked = data.alerts_enabled;
    $("eventMetric").textContent = data.events.length;
    $("eventCount").textContent = data.events.length + " EVENTS";
    renderEvents(data.events);
  } catch (_) {}
}
function renderEvents(events) {
  const list = $("eventList");
  if (!events.length) {
    list.innerHTML = '<div class="no-events">No events yet. Start monitoring to populate the activity log.</div>';
    return;
  }
  list.innerHTML = events.slice(0,8).map(ev => {
    const sev = ev.severity === "danger" ? "danger" : ev.severity === "warning" ? "warning" : "";
    return `<div class="event-row"><span class="event-type">${escapeHtml(ev.type)}</span><span>${escapeHtml(ev.message)}</span><span class="event-time">${escapeHtml(ev.time)}</span><span class="event-status"><span class="status-pill ${sev}">${ev.severity.toUpperCase()}</span></span></div>`;
  }).join("");
}
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function tick() {
  const now = new Date();
  $("videoClock").textContent = now.toLocaleTimeString();
}
setInterval(tick, 1000); tick(); refreshStatus();
