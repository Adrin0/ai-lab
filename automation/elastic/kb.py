"""Minimal Kibana/ES API helper. Uses the elastic superuser from secrets/elastic.env (never printed) and the stack CA."""
import json, ssl, base64, os, urllib.request, urllib.error
_here = os.path.dirname(os.path.abspath(__file__))
_root = os.path.join(_here, "../..")
_env = dict(l.strip().split("=", 1) for l in open(os.path.join(_root, "secrets/elastic.env")) if "=" in l and not l.startswith("#"))
_auth = "Basic " + base64.b64encode(f"elastic:{_env['ELASTIC_PASSWORD']}".encode()).decode()
_ctx = ssl.create_default_context(cafile=os.path.join(_root, "infrastructure/elastic/ca.crt"))
KB, ES = "https://192.168.1.60:5601", "https://192.168.1.60:9200"
def _req(base, path, data=None, method=None, raw=False):
    h = {"Authorization": _auth, "kbn-xsrf": "true", "elastic-api-version": "2023-10-31"}
    body = None
    if data is not None:
        h["Content-Type"] = "application/json"; body = json.dumps(data).encode()
    r = urllib.request.Request(base + path, data=body, headers=h, method=method or ("POST" if data is not None else "GET"))
    try:
        with urllib.request.urlopen(r, context=_ctx, timeout=120) as resp:
            t = resp.read(); return t.decode() if raw else (json.loads(t) if t else {})
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        raise RuntimeError(f"HTTP {e.code} {path}: {t[:600]}")
def kb(path, data=None, method=None, raw=False): return _req(KB, path, data, method, raw)
def es(path, data=None, method=None, raw=False): return _req(ES, path, data, method, raw)
