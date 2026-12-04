"""Minimal OPNsense API helper. Credentials are read from secrets/opnsense-apikey.txt and never printed."""
import json, ssl, urllib.request, base64, os
BASE = "https://192.168.1.50/api/"
_here = os.path.dirname(os.path.abspath(__file__))
_kv = dict(l.strip().split("=", 1) for l in open(os.path.join(_here, "../../secrets/opnsense-apikey.txt")) if "=" in l)
_auth = "Basic " + base64.b64encode(f"{_kv['key']}:{_kv['secret']}".encode()).decode()
_ctx = ssl.create_default_context(); _ctx.check_hostname = False; _ctx.verify_mode = ssl.CERT_NONE
def call(path, data=None):
    req = urllib.request.Request(BASE + path, method="POST" if data is not None else "GET",
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Authorization": _auth, **({"Content-Type": "application/json"} if data is not None else {})})
    with urllib.request.urlopen(req, context=_ctx, timeout=30) as r:
        return json.loads(r.read() or b"{}")
