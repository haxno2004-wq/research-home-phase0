from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import json, html
from core.database import init_db, list_projects, recent_runs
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
#output{margin-top:18px}.small{font-size:13px}
</style></head><body><main><h1>HAXNO AI Command Center</h1>
<div class="muted">Local dashboard · Standard-library edition · No paid services required</div>
<p class="small">Starter workflows only. Paper trading only; no live broker orders.</p>
<div class="grid" id="modules"></div><section id="output" class="card"><b>Activity</b><p class="muted">Choose a module to run its starter workflow.</p></section>
<section class="card" style="margin-top:16px"><b>Recent task history</b><div id="history" class="small muted">Loading…</div></section>
</main><script>
async function load(){let r=await fetch('/api/modules');let d=await r.json();document.getElementById('modules').innerHTML=d.map(m=>`<div class="card"><h3>${m.name}</h3><p class="muted">${m.description}</p><button onclick="runModule('${m.id}')">Run starter</button></div>`).join('');history();}
async function runModule(id){let box=document.getElementById('output');box.innerHTML='<b>Running…</b>';let r=await fetch('/api/run/'+id,{method:'POST'});let d=await r.json();box.innerHTML='<b>Result</b><pre>'+escapeHtml(JSON.stringify(d,null,2))+'</pre>';history();}
async function history(){let r=await fetch('/api/history');let d=await r.json();document.getElementById('history').innerHTML=d.length?d.map(x=>`${escapeHtml(x.created_at)} · ${escapeHtml(x.module_id)} · ${escapeHtml(x.status)} · ${escapeHtml(x.message)}`).join('<br>'):'No tasks yet.';}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
load();
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            data = PAGE.encode("utf-8")
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        elif path == "/api/modules":
            self.send_json([{k:p[k] for k in ("id","name","description")} for p in get_plugins()])
        elif path == "/api/history":
            self.send_json(recent_runs())
        elif path == "/api/projects":
            self.send_json(list_projects())
        else:
            self.send_json({"error":"Not found"},404)
    def do_POST(self):
        path = urlparse(self.path).path
        if path.startswith("/api/run/"):
            module_id = path.rsplit("/",1)[-1]
            self.send_json(run_module(module_id, {}))
        else:
            self.send_json({"error":"Not found"},404)
    def log_message(self, fmt, *args):
        print("[dashboard] " + (fmt % args))

def main():
    init_db()
    for p in get_plugins():
        from core.database import upsert_project
        upsert_project({"id":p["id"],"name":p["name"],"description":p["description"],"status":"starter"})
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"HAXNO dashboard running at http://{HOST}:{PORT}")
    print("Keep this window open. Press Ctrl+C to stop.")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\\nStopping dashboard.")
    finally: server.server_close()

if __name__ == "__main__":
    main()
