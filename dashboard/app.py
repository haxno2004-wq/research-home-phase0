from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import json
from core.database import (init_db, list_projects, recent_runs,
                           recent_events, metrics_summary, upsert_project)
from core.registry import get_plugins
from core.task_runner import run_module

HOST, PORT = "127.0.0.1", 8501

PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HAXNO AI Command Center</title><style>
body{font:16px Segoe UI,Arial;background:#101827;color:#e8eef8;margin:0;padding:28px}
main{max-width:1050px;margin:auto}h1{margin-bottom:6px}.muted{color:#a9b7cb}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-top:22px}
.card{background:#1b2940;border:1px solid #31435f;border-radius:12px;padding:18px}
button{background:#6ea8fe;border:0;border-radius:7px;padding:9px 13px;cursor:pointer;font-weight:600}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1220;padding:12px;border-radius:8px}
#output{margin-top:18px}.small{font-size:13px}table{width:100%;border-collapse:collapse;font-size:14px}
td,th{padding:5px 8px;border-bottom:1px solid #31435f;text-align:left}
.ok{color:#7ee787}.err{color:#ff7b72}.info{color:#a5d6ff}
</style></head><body><main><h1>HAXNO AI Command Center</h1>
<div class="muted">Local dashboard · Standard-library edition · No paid services required</div>
<p class="small">Starter workflows only. Paper trading only; no live broker orders.</p>
<div class="grid" id="modules"></div><section id="output" class="card"><b>Activity</b><p class="muted">Choose a module to run its starter workflow.</p></section>
<section class="card" style="margin-top:16px"><b>Recent task history</b><div id="history" class="small muted">Loading…</div></section>
<section class="card" style="margin-top:16px"><b>Module events</b><div id="events" class="small muted">Loading…</div></section>
<section class="card" style="margin-top:16px"><b>Metrics · last 7 days</b><div id="metrics" class="small muted">Loading…</div></section>
</main><script>
async function load(){let r=await fetch('/api/modules');let d=await r.json();document.getElementById('modules').innerHTML=d.map(m=>`<div class="card"><h3>${m.name}</h3><p class="muted">${m.description}</p>${m.link?`<a href="${m.link}" target="_blank" rel="noopener" style="display:inline-block;margin:4px 0 8px;font-weight:600;color:#8ab4ff;text-decoration:none">Open ↗</a><br>`:""}<button onclick="runModule('${m.id}')">Run starter</button></div>`).join('');history();}
async function runModule(id){let box=document.getElementById('output');box.innerHTML='<b>Running…</b>';let r=await fetch('/api/run/'+id,{method:'POST'});let d=await r.json();box.innerHTML='<b>Result</b><pre>'+escapeHtml(JSON.stringify(d,null,2))+'</pre>';}
async function history(){
  let r=await fetch('/api/history');let d=await r.json();
  document.getElementById('history').innerHTML=d.length?d.map(x=>`<div>${escapeHtml(x.created_at)} · <b>${escapeHtml(x.module_id)}</b> · ${escapeHtml(x.task_name||'')} · <span class="${x.status==='success'?'ok':'err'}">${escapeHtml(x.status)}</span> · ${escapeHtml(x.message)}</div>`).join(''):'No tasks yet.';
  let e=await fetch('/api/events');let ev=await e.json();
  document.getElementById('events').innerHTML=ev.length?ev.map(x=>`<div><span class="${x.level==='error'?'err':'info'}">${escapeHtml(x.level)}</span> · ${escapeHtml(x.created_at)} · <b>${escapeHtml(x.module_id)}</b> · ${escapeHtml(x.message)}</div>`).join(''):'No events yet.';
  let m=await fetch('/api/metrics');let ms=await m.json();
  document.getElementById('metrics').innerHTML=ms.length?`<table><tr><th>Module</th><th>Metric</th><th>7-day total</th><th>Last day</th></tr>`+ms.map(x=>`<tr><td>${escapeHtml(x.module_id)}</td><td>${escapeHtml(x.key)}</td><td>${x.total}</td><td>${escapeHtml(x.last_day)}</td></tr>`).join('')+'</table>':'No metrics yet. Modules record metrics as you use them.';
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            data = PAGE.encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        elif path == "/api/modules":
            self.send_json([p.to_dict() for p in get_plugins()])
        elif path == "/api/history":
            self.send_json(recent_runs())
        elif path == "/api/events":
            self.send_json(recent_events(limit=30))
        elif path == "/api/metrics":
            self.send_json(metrics_summary(days=7))
        elif path == "/api/projects":
            self.send_json([p.to_dict() for p in list_projects()])
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path.startswith("/api/run/"):
            module_id = path.rsplit("/", 1)[-1]
            self.send_json(run_module(module_id, {}))
        else:
            self.send_json({"error": "Not found"}, 404)

    def log_message(self, fmt, *args):
        print("[dashboard] " + (fmt % args))


def main():
    init_db()
    for p in get_plugins():
        upsert_project(p.to_dict())
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"HAXNO dashboard running at http://{HOST}:{PORT}")
    print("Keep this window open. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
