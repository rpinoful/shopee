import market
import sqlite3, json, webbrowser, os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
root=Path(__file__).resolve().parent
html=(root/'Radar.html').read_text('utf8')
seed=json.loads(html.split('const seed=')[1].splitlines()[0])
db=sqlite3.connect(root/'radar.sqlite')
db.execute('CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT)')
market.init(db)
def snapshot():
    return db.execute('SELECT id,payload FROM revisions ORDER BY id DESC LIMIT 1').fetchone()
if not snapshot():
    db.execute('INSERT INTO revisions(payload) VALUES(?)',(json.dumps(seed),))
    db.commit()
host='127.0.0.1:8765'
url='http://'+host
class Radar(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host')!=host or self.path!='/':
            return self.send_error(404)
        revision,data=snapshot()
        js="""let revision=REV
function save(){
let req=new XMLHttpRequest()
req.open('POST','/save',false)
req.setRequestHeader('X-Revision',String(revision))
req.send(JSON.stringify(db))
if(req.status!==200){backup();alert('Falha ao salvar. Recarregue a página e confira a cópia.');throw Error('save')}
revision=Number(req.responseText);location.reload()}
""".replace('REV',str(revision))
        page=html.replace("JSON.parse(localStorage.getItem(key)||'null')||seed",data.replace('<',r'\u003c')).replace('function save(){localStorage.setItem(key,JSON.stringify(db));draw()}',js).replace('Dados locais neste navegador','Dados locais em SQLite')
        page=page.replace("<nav id=tabs>",market.panel(db,json.loads(data))+"<nav id=tabs>",1)
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(page.encode())
    def do_POST(self):
        if self.path not in ('/save','/refresh') or self.headers.get('Origin')!=url or self.headers.get('Host')!=host:
            return self.send_error(403)
        if self.path=='/refresh':
            try:
                market.refresh(db)
            except Exception as exc:
                print(type(exc).__name__)
                return self.send_error(502,'Falha na coleta. Historico preservado. Volte ao painel.')
            self.send_response(303)
            self.send_header('Location','/')
            self.end_headers()
            return
        if self.headers.get('X-Revision')!=str(snapshot()[0]):
            return self.send_error(409)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=10000000: raise ValueError()
            items=json.loads(self.rfile.read(size))
            if not isinstance(items,list) or not items or any(type(x['id'])!=int or not isinstance(x['name'],str) for x in items):raise ValueError()
        except (KeyError,TypeError,ValueError):
            return self.send_error(400)
        with db:
            market.record(db,items)
            db.execute('INSERT INTO revisions(payload) VALUES(?)',(json.dumps(items),))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(str(snapshot()[0]).encode())
if __name__=='__main__':
    import sys
    if '--refresh' in sys.argv:
        print(market.refresh(db),'termos coletados')
        sys.exit()
    server=HTTPServer(('127.0.0.1',8765),Radar)
    print(url,flush=True)
    if not os.getenv('NO_BROWSER'): webbrowser.open(url)
    server.serve_forever()
