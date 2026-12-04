from flask import Flask, Response, jsonify, render_template, request
import cv2
import threading
import time
from datetime import datetime
from collections import deque

app = Flask(__name__)

class SurveillanceEngine:
    def __init__(self):
        self.camera = None
        self.lock = threading.Lock()
        self.running = False
        self.night_vision = False
        self.motion_enabled = True
        self.alerts_enabled = True
        self.frame = None
        self.events = deque(maxlen=100)
        self.motion_history = deque(maxlen=12)
        self.bg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=32, detectShadows=True)
        self.last_motion_log = 0
        self.last_review_alert = 0
        self.camera_index = 0
        self.thread = None
        self.status = "Offline"

    def log(self, event_type, message, severity="info"):
        item = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "type": event_type,
            "message": message,
            "severity": severity
        }
        with self.lock:
            self.events.appendleft(item)

    def start(self, camera_index=0):
        if self.running:
            return True
        self.camera_index = camera_index
        self.camera = cv2.VideoCapture(camera_index)
        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            self.status = "Camera unavailable"
            return False
        self.running = True
        self.status = "Monitoring"
        self.log("SYSTEM", "Camera connected. Monitoring started.", "success")
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        return True

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)
        if self.camera:
            self.camera.release()
            self.camera = None
        self.status = "Offline"
        self.log("SYSTEM", "Monitoring stopped.", "info")

    def _capture_loop(self):
        while self.running and self.camera:
            ok, frame = self.camera.read()
            if not ok:
                self.status = "Camera feed interrupted"
                self.running = False
                self.log("CAMERA", "Unable to read from camera.", "warning")
                break

            frame = cv2.resize(frame, (960, 540))
            display = frame.copy()
            motion_detected = False
            suspicious = False
            motion_area = 0

            if self.motion_enabled:
                mask = self.bg.apply(frame)
                mask = cv2.threshold(mask, 220, 255, cv2.THRESH_BINARY)[1]
                mask = cv2.medianBlur(mask, 5)
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                boxes = []
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > 1400:
                        x, y, w, h = cv2.boundingRect(contour)
                        boxes.append((x, y, w, h, area))
                        motion_area += area
                motion_detected = bool(boxes)
                self.motion_history.append(1 if motion_detected else 0)

                for x, y, w, h, area in boxes:
                    cv2.rectangle(display, (x, y), (x+w, y+h), (0, 220, 255), 2)
                    cv2.putText(display, "MOTION", (x, max(22, y-8)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 2)

                # This is a transparent heuristic, not a trained theft classifier.
                sustained_motion = sum(self.motion_history) >= 9
                large_motion = motion_area > 65000
                suspicious = sustained_motion or large_motion

                now = time.time()
                if motion_detected and now - self.last_motion_log > 8:
                    self.last_motion_log = now
                    self.log("MOTION", f"Movement detected ({len(boxes)} region(s)).", "warning")
                if suspicious and self.alerts_enabled and now - self.last_review_alert > 12:
                    self.last_review_alert = now
                    self.log("REVIEW", "Unusual or sustained movement detected. Review footage.", "danger")

            if self.night_vision:
                lab = cv2.cvtColor(display, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                enhanced = cv2.merge((clahe.apply(l), a, b))
                display = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
                display = cv2.convertScaleAbs(display, alpha=1.25, beta=18)

            label = "NIGHT VISION ON" if self.night_vision else "STANDARD VIEW"
            cv2.putText(display, label, (22, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (90, 255, 170), 2)
            cv2.putText(display, datetime.now().strftime("%Y-%m-%d  %H:%M:%S"),
                        (22, 515), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

            with self.lock:
                self.frame = display
            time.sleep(0.025)

    def get_jpeg(self):
        with self.lock:
            if self.frame is None:
                return None
            ok, encoded = cv2.imencode(".jpg", self.frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
            return encoded.tobytes() if ok else None

engine = SurveillanceEngine()

@app.route("/")
def index():
    return render_template("index.html")

def generate_frames():
    while True:
        data = engine.get_jpeg()
        if data is None:
            time.sleep(0.1)
            continue
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + data + b"\r\n")

@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(), mimetype="multipart/x-mixed-replace; boundary=frame")

@app.post("/api/start")
def start_camera():
    payload = request.get_json(silent=True) or {}
    try:
        camera_index = int(payload.get("camera_index", 0))
    except (TypeError, ValueError):
        camera_index = 0
    if engine.start(camera_index):
        return jsonify(ok=True, status=engine.status)
    return jsonify(ok=False, status=engine.status,
                   error="Camera could not be opened. Check permissions and that it is not in use."), 400

@app.post("/api/stop")
def stop_camera():
    engine.stop()
    return jsonify(ok=True, status=engine.status)

@app.post("/api/settings")
def settings():
    payload = request.get_json(silent=True) or {}
    if "night_vision" in payload:
        engine.night_vision = bool(payload["night_vision"])
        engine.log("SETTING", "Night vision " + ("enabled." if engine.night_vision else "disabled."))
    if "motion_enabled" in payload:
        engine.motion_enabled = bool(payload["motion_enabled"])
        engine.log("SETTING", "Motion detection " + ("enabled." if engine.motion_enabled else "disabled."))
    if "alerts_enabled" in payload:
        engine.alerts_enabled = bool(payload["alerts_enabled"])
    return jsonify(ok=True, night_vision=engine.night_vision,
                   motion_enabled=engine.motion_enabled, alerts_enabled=engine.alerts_enabled)

@app.get("/api/status")
def status():
    with engine.lock:
        events = list(engine.events)
    return jsonify(status=engine.status, running=engine.running,
                   night_vision=engine.night_vision, motion_enabled=engine.motion_enabled,
                   alerts_enabled=engine.alerts_enabled, events=events)

if __name__ == "__main__":
    try:
        app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
    finally:
        engine.stop()
