import json
import urllib.error
import urllib.request

import teams_notify as tn
from teams_notify import Forwarder, clean_popup_texts, parse_toast, serve_ui

msg = b'<toast><visual><binding template="ToastGeneric"><text>Jane Doe</text><text>Hi</text><text> </text><text>there</text></binding></visual></toast>'
assert parse_toast(msg) == ("Jane Doe", "Hi\nthere")

call = '<toast scenario="incomingCall"><visual><binding><text>John</text></binding></visual></toast>'
assert parse_toast(call) == ("📞 John", "")

assert parse_toast("<toast/>") == ("Notification", "")
assert parse_toast("<toast") is None
raw = ["sample message Alice Smith", "Send reaction", "Alice Smith", "sample message", "Send a quick reply", "Reply"]
assert clean_popup_texts(raw) == ["Alice Smith", "sample message"]
meeting = ["Pinned window", "Team Standup", "Bob Jones started the meeting", "Join", "Message"]
assert clean_popup_texts(meeting) == ["Team Standup", "Bob Jones started the meeting"]

sent = []
tn.push = lambda token, title, body: sent.append((token, title, body))
fwd = Forwarder(token="tok")
fwd.handle("A", "1")
fwd.toggle()
fwd.handle("B", "2")
assert sent == [("tok", "A", "1")]
assert [(e["title"], e["sent"], e["status"]) for e in fwd.state()["history"]] == [
    ("B", False, "Not sent: paused"), ("A", True, "Sent")]

def failing_push(token, title, body):
    raise OSError("boom")

tn.push = failing_push
fwd = Forwarder(token="tok")
fwd.handle("C", "3")
assert fwd.state()["history"][0]["status"] == "Failed: boom"

dry = Forwarder(token=None, dry_run=True)
dry.handle("D", "4")
assert dry.state()["history"][0]["status"] == "Not sent: dry run"

server = serve_ui(Forwarder(token=None, dry_run=True), 0)
base = f"http://127.0.0.1:{server.server_address[1]}"
try:
    urllib.request.urlopen(urllib.request.Request(base + "/api/toggle", method="POST"))
    raise AssertionError("toggle without X-Requested-With must be rejected")
except urllib.error.HTTPError as e:
    assert e.code == 403
state = json.load(urllib.request.urlopen(urllib.request.Request(
    base + "/api/toggle", method="POST", headers={"X-Requested-With": "fetch"})))
assert state == {"enabled": False, "history": []}
assert json.load(urllib.request.urlopen(base + "/api/state")) == {"enabled": False, "history": []}
assert b"Teams Notify" in urllib.request.urlopen(base + "/").read()
server.shutdown()
print("ok")
