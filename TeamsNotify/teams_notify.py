"""Forward app notifications to Pushbullet. Defaults to New Microsoft Teams (ms-teams).

New Teams draws its own popup window and does not use the Windows notification store,
so for ms-teams this watches popup windows and reads their text with UI Automation.
Other apps are read from the Windows notification database.
"""
import argparse
import ctypes
import json
import os
import sqlite3
import sys
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import deque
from contextlib import closing
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import uiautomation as auto

TEAMS_APP = "ms-teams"
HISTORY_LIMIT = 200
NOISE_PHRASES = (
    "Microsoft Teams - Web content", "Chrome Legacy Window", "Message preview hidden", "Message preview.",
    "More options", "Dismiss notification", "Microsoft Teams",
)
ACTION_LABELS = {"Send reaction", "Send a quick reply", "Reply", "Join", "Message", "| Pinned window", "| Pinned window - Web content",
                 "Accept with video", "Accept with audio", "Decline call"}
DB_PATH = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Notifications\wpndatabase.db")
QUERY = """
    select n.Id, h.PrimaryId, n.Payload
    from Notification n
    join NotificationHandler h on h.RecordId = n.HandlerId
    where n.Type = 'toast'
    order by n.[Order]
"""
EVENT_OBJECT_SHOW = 0x8002
OBJID_WINDOW = 0
CHILDID_SELF = 0
WINEVENT_OUTOFCONTEXT = 0x0000
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PM_REMOVE = 0x0001

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


def push(token, title, body):
    req = urllib.request.Request(
        "https://api.pushbullet.com/v2/pushes",
        data=json.dumps({"type": "note", "title": title, "body": body}).encode(),
        headers={"Access-Token": token, "Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=15).close()


def fetch_toasts(app):
    """Return (id, app_id, payload) rows for toasts whose app ID contains app, or None if the database can't be read."""
    try:
        uri = Path(DB_PATH).as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as conn:
            rows = conn.execute(QUERY).fetchall()
    except (sqlite3.Error, ValueError):
        return None
    return [row for row in rows if app in row[1].lower()]


def parse_toast(payload):
    """Return (title, body) from toast XML, or None if the XML is malformed."""
    try:
        root = ET.fromstring(payload)
    except (ET.ParseError, TypeError):
        return None
    texts = [t.text.strip() for t in root.iter("text") if t.text and t.text.strip()]
    title = texts[0] if texts else "Notification"
    if root.get("scenario") == "incomingCall":
        title = "📞 " + title
    return title, "\n".join(texts[1:])


def wait_for_toasts(app, poll_seconds=1.0):
    """Yield (title, body) for each toast from apps matching app that arrives after this call."""
    snapshot = fetch_toasts(app)
    while snapshot is None:
        time.sleep(poll_seconds)
        snapshot = fetch_toasts(app)
    seen = {row[0] for row in snapshot}
    while True:
        time.sleep(poll_seconds)
        for id_, _, payload in fetch_toasts(app) or []:
            if id_ in seen:
                continue
            seen.add(id_)
            parsed = parse_toast(payload)
            if parsed is not None:
                yield parsed


def _value(ctrl):
    pattern = ctrl.GetPattern(auto.PatternId.ValuePattern)
    return pattern.Value if pattern else ""


def _collect_text(hwnd):
    root = auto.ControlFromHandle(hwnd)
    if not root:
        return []
    found = {}
    for ctrl, _ in auto.WalkControl(root):
        for text in (ctrl.Name, _value(ctrl)):
            text = (text or "").strip()
            for noise in NOISE_PHRASES:
                text = text.replace(noise, "")
            text = text.strip()
            if text and not text.startswith("https://"):
                found.setdefault(text, None)
    return clean_popup_texts(found)


def clean_popup_texts(texts):
    kept = [t for t in texts if t not in ACTION_LABELS]
    return [t for t in kept if not any(o != t and o in t for o in kept)]


def read_popup_text(hwnd, timeout=2.0, interval=0.1):
    """Return unique text from a popup's UI Automation tree, retrying briefly while WebView content loads."""
    with auto.UIAutomationInitializerInThread():
        deadline = time.monotonic() + timeout
        while True:
            try:
                texts = _collect_text(hwnd)
            except Exception:
                texts = []
            if texts or time.monotonic() >= deadline:
                return texts
            time.sleep(interval)


def owner_exe(hwnd):
    """Return the lowercase executable name of the process that owns hwnd."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buf))
        kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
        return os.path.basename(buf.value).lower()
    finally:
        kernel32.CloseHandle(handle)


def is_popup(hwnd):
    """Toast popups are small topmost windows; main application windows are much larger."""
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    topmost = bool(user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)
    return topmost and 150 <= width <= 550 and 50 <= height <= 350


def wait_for_popups(app):
    """Yield (executable name, hwnd) whenever a popup from a process matching app is shown. Runs until closed."""
    WinEventProc = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND,
                                      wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD)
    user32.SetWinEventHook.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE, WinEventProc,
                                       wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
    user32.SetWinEventHook.restype = wintypes.HANDLE
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    popups = []

    def on_show(hook, event, hwnd, id_object, id_child, thread, ms):
        if id_object != OBJID_WINDOW or id_child != CHILDID_SELF or not hwnd:
            return
        exe = owner_exe(hwnd)
        if app in exe and is_popup(hwnd):
            popups.append((exe, hwnd))

    # Keep a reference to the callback so it is not garbage collected while the hook is active.
    hook_proc = WinEventProc(on_show)
    hook = user32.SetWinEventHook(EVENT_OBJECT_SHOW, EVENT_OBJECT_SHOW, None, hook_proc, 0, 0,
                                  WINEVENT_OUTOFCONTEXT)
    if not hook:
        raise ctypes.WinError()
    msg = wintypes.MSG()
    try:
        while True:
            # Out-of-context hooks are only delivered while this thread pumps messages.
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            while popups:
                yield popups.pop(0)
            time.sleep(0.05)
    finally:
        user32.UnhookWinEvent(hook)


def load_env(path):
    """Return KEY=VALUE pairs from a .env file (empty if missing)."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        pairs = (line.split("=", 1) for line in f if "=" in line and not line.lstrip().startswith("#"))
        return {k.strip(): v.strip().strip("\"'") for k, v in pairs}


def popup_notifications(app):
    for exe, hwnd in wait_for_popups(app):
        texts = read_popup_text(hwnd)
        yield exe.removesuffix(".exe"), "\n".join(texts) or "New notification"


class Forwarder:
    """Pushes notifications while sending is enabled and keeps a history of what was detected and sent."""

    def __init__(self, token, dry_run=False):
        self.token = token
        self.dry_run = dry_run
        self.enabled = True
        self.lock = threading.Lock()
        self.history = deque(maxlen=HISTORY_LIMIT)

    def handle(self, title, body):
        with self.lock:
            enabled = self.enabled
        sent = False
        if self.dry_run:
            status = "Not sent: dry run"
        elif not enabled:
            status = "Not sent: paused"
        else:
            try:
                push(self.token, title, body)
                sent, status = True, "Sent"
            except OSError as e:
                status = f"Failed: {e}"
                print(f"Push failed: {e}", file=sys.stderr)
        entry = {"time": time.strftime("%H:%M:%S"), "title": title, "body": body, "sent": sent, "status": status}
        with self.lock:
            self.history.append(entry)

    def toggle(self):
        with self.lock:
            self.enabled = not self.enabled
        return self.state()

    def state(self):
        with self.lock:
            return {"enabled": self.enabled, "history": list(reversed(self.history))}


UI_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Teams Notify</title>
<style>
body { font-family: "Segoe UI", sans-serif; margin: 16px; color: #222; }
#toggle { padding: 6px 14px; font-size: 14px; cursor: pointer; margin-bottom: 12px; }
#list { height: 75vh; overflow-y: auto; border: 1px solid #ccc; padding: 8px 12px; }
.item { border-bottom: 1px solid #eee; padding: 8px 0; }
.meta { font-size: 12px; color: #666; }
.title { font-weight: 600; white-space: pre-wrap; }
.body { white-space: pre-wrap; }
.sent { color: #1a7f37; }
.skip { color: #9a6700; }
.fail { color: #cf222e; }
</style>
</head>
<body>
<button id="toggle"></button>
<div id="list"></div>
<script>
const toggle = document.getElementById("toggle");
const list = document.getElementById("list");
let lastJson = "";

function entryElement(entry) {
  const cls = entry.sent ? "sent" : entry.status.startsWith("Failed") ? "fail" : "skip";
  const div = document.createElement("div");
  div.className = "item";
  const meta = document.createElement("div");
  meta.className = "meta";
  const status = document.createElement("span");
  status.className = cls;
  status.textContent = entry.status;
  meta.append(entry.time + " · ", status);
  const title = document.createElement("div");
  title.className = "title";
  title.textContent = entry.title;
  div.append(meta, title);
  if (entry.body) {
    const body = document.createElement("div");
    body.className = "body";
    body.textContent = entry.body;
    div.append(body);
  }
  return div;
}

function render(state) {
  toggle.textContent = state.enabled ? "Sending: ON (click to pause)" : "Sending: OFF (click to resume)";
  const json = JSON.stringify(state.history);
  if (json === lastJson) return;
  lastJson = json;
  const scroll = list.scrollTop;
  const items = state.history.map(entryElement);
  if (!items.length) {
    const empty = document.createElement("div");
    empty.className = "meta";
    empty.textContent = "No notifications yet.";
    items.push(empty);
  }
  list.replaceChildren(...items);
  list.scrollTop = scroll;
}

async function refresh() {
  render(await (await fetch("/api/state")).json());
}

toggle.onclick = async () => {
  render(await (await fetch("/api/toggle", { method: "POST", headers: { "X-Requested-With": "fetch" } })).json());
};

refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
"""


class UIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self._reply(200, "text/html; charset=utf-8", UI_PAGE.encode())
        elif self.path == "/api/state":
            self._reply_json(self.server.forwarder.state())
        else:
            self._reply(404, "text/plain; charset=utf-8", b"Not found")

    def do_POST(self):
        # Cross-site pages cannot add this header without a CORS preflight, which this server never grants.
        if self.headers.get("X-Requested-With") != "fetch":
            self._reply(403, "text/plain; charset=utf-8", b"Forbidden")
        elif self.path == "/api/toggle":
            self._reply_json(self.server.forwarder.toggle())
        else:
            self._reply(404, "text/plain; charset=utf-8", b"Not found")

    def _reply_json(self, data):
        self._reply(200, "application/json", json.dumps(data).encode())

    def _reply(self, code, content_type, body):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def serve_ui(forwarder, port):
    """Serve the toggle page on 127.0.0.1 in a background thread and return the server."""
    server = ThreadingHTTPServer(("127.0.0.1", port), UIHandler)
    server.forwarder = forwarder
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", default=TEAMS_APP,
                        help="Substring of the app's executable name (ms-teams) or notification app ID "
                             "(all other apps), case-insensitive")
    parser.add_argument("--dry-run", action="store_true", help="Print notifications instead of pushing them")
    parser.add_argument("--ui-port", type=int, default=8326,
                        help="Port for the local web UI at http://127.0.0.1:PORT that toggles sending and shows "
                             "history. 0 disables it (default: 8326 ('Team' in T9))")
    args = parser.parse_args()
    app = args.app.lower()

    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    token = load_env(env_path).get("PUSHBULLET_TOKEN") or os.environ.get("PUSHBULLET_TOKEN")
    if not token and not args.dry_run:
        sys.exit(f"Set PUSHBULLET_TOKEN in {env_path} (see .env.example) or use --dry-run.")
    forwarder = Forwarder(token, dry_run=args.dry_run)
    if args.ui_port:
        try:
            serve_ui(forwarder, args.ui_port)
            print(f"Web UI: http://127.0.0.1:{args.ui_port}", flush=True)
        except OSError as e:
            print(f"Web UI unavailable on port {args.ui_port}: {e}", file=sys.stderr)
    notifications = popup_notifications(app) if TEAMS_APP in app else wait_for_toasts(app)
    print(f"Watching for {app} notifications. Ctrl+C to stop.", flush=True)
    try:
        for title, body in notifications:
            print(f"[{time.strftime('%H:%M:%S')}] {title}", body, sep="\n  ", flush=True)
            forwarder.handle(title, body)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
