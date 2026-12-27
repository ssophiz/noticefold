"""Noticefold local app. Run python app.py, then open the printed loopback URL."""
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from pathlib import Path
from urllib.parse import urlsplit
from agent import run, new_trace, NOTICES, FIELDS, ENGINE, PROGRAMS, MODEL, iso_day
from bench import score, benchmark, EVAL_ENGINE
from boundary import prompt
from intake import chosen

ASSETS=Path(__file__).resolve().parent/'site'
STATIC={'/':'index.html','/style.css':'style.css','/app.js':'app.js','/mark.svg':'mark.svg'}
STATIC.update({'/review':'review.html', '/review.js':'review.js', '/review.css':'review.css'})

def perform(payload):
    if not isinstance(payload,dict): raise ValueError
    question=payload.get('question')
    program=payload.get('program')
    day=payload.get('day')
    previous=payload.get('previous')
    if not (isinstance(question,str) and 0<len(question)<=220 and
            isinstance(program,str) and program in PROGRAMS and iso_day(day) and
            (previous is None or isinstance(previous,str) and previous in FIELDS)):raise ValueError
    t=new_trace()
    with t.span("step"):
        result=run(question,program,day,previous,tracer=t)
        if result['field'] in FIELDS:
            with t.span("evaluate",{"status":result['status']}):
                result['eval']=score(result)
        else: result['eval']=None
    result['trace']=t.export()
    return result

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        # Never log request paths or messages.
        pass
    def respond(self,code,content,mime='application/json'):
        if not isinstance(content,bytes):
            content=json.dumps(content,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Length",str(len(content)))
        self.end_headers();self.wfile.write(content)
    def local_request(self):
        hosts={x+':'+str(self.server.server_port) for x in ['127.0.0.1','localhost']}
        return self.headers.get('Host') in hosts and self.headers.get('Origin') in {None,*('http://'+h for h in hosts)}
    def do_GET(self):
        if not self.local_request():return self.respond(403,{})
        path=urlsplit(self.path).path
        if path in STATIC:
            f=ASSETS/STATIC[path]
            return self.respond(200,f.read_bytes(),{'.js':'text/javascript','.html':'text/html','.css':'text/css','.svg':'image/svg+xml'}[f.suffix])
        if path=='/metadata':
            return self.respond(200,{'notices':NOTICES,'model':MODEL,'trace':ENGINE,'eval':EVAL_ENGINE})
        return self.respond(404,{})
    def do_POST(self):
        if not self.local_request() or self.headers.get_content_type()!='application/json':
            return self.respond(403,{})
        try:
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<4096: raise ValueError
            data=json.loads(self.rfile.read(length))
            if self.path in ('/study','/walk'):
                import study
                if not isinstance(data,dict) or set(data) != (set() if self.path=='/study' else {'id'}):
                    raise ValueError
                try:
                    result = study.compare() if self.path=='/study' else study.walk(data['id'])
                except (ImportError,RuntimeError):
                    return self.respond(503,{'error':'Study paused. Check the local SDK installation and file hashes.'})
                return self.respond(200,result)
            if self.path=='/topic':return self.respond(200,prompt(data))
            if self.path=='/rule':
                result=perform(chosen(data))
                result['origin']='explicit topic'
                return self.respond(200,result)
            if self.path=='/pairs':
                from paired_eval import paired
                return self.respond(200,paired())
            if self.path=='/bench':return self.respond(200,benchmark())
            if self.path=='/audit':
                from replay import audit
                return self.respond(200,audit())
            return self.respond(404,{})
        except (ValueError,TypeError,UnicodeDecodeError):
            self.respond(400,{'error':'Check the question, voucher and date.'})
        except Exception:
            self.respond(500,{'error':'Run failed. No decision. Check your local installation.'})

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8347)
    parser.add_argument('--open',action='store_true',help='Open the local desk in the default browser')
    args=parser.parse_args()
    with HTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f"Noticefold · http://127.0.0.1:{server.server_port}  (Ctrl+C to quit)", flush=True)
        print(ENGINE, EVAL_ENGINE,sep="\n",flush=True)
        if args.open:
            import webbrowser
            webbrowser.open(f'http://127.0.0.1:{server.server_port}/')
        try:server.serve_forever()
        except KeyboardInterrupt:pass
