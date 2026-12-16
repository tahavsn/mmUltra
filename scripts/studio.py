"""Loopback-only mmUltra Studio. Run with the renderer's Python environment."""
import argparse
import json
import mimetypes
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from engine import (ROOT, RENDERS, WORK, PROFILE, SOURCES, DEFAULTS, exports,
                    profile, render, validate_profile, write)

WEB = ROOT/'studio'
LOCK = threading.Lock()
JOB = {}


def worker(data, folder):
    try:
        render(data,folder,lambda text: JOB.update(stage=text))
        JOB.update(state='done',stage='Ready')
    except Exception as exc:
        JOB.update(state='error',stage=str(exc)[:300])
    finally:
        LOCK.release()


class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        host=f'127.0.0.1:{self.server.server_port}'
        return self.headers.get('Host')==host and self.headers.get('Origin', 'http://'+host)=='http://'+host

    def reply(self, obj, status=200):
        raw=json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if not self.allowed() or self.headers.get_content_type()!='application/json':
            return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=3000000:
                raise ValueError('Invalid request size.')
            data=json.loads(self.rfile.read(size))
            if self.path=='/profile':
                settings=validate_profile(data)
                with PROFILE_LOCK:
                    write(PROFILE,settings)
                return self.reply(settings)
            if self.path!='/render' or data['key'] not in SOURCES or data['lang'] not in ('en','de'):
                raise ValueError('Invalid request.')
            if set(data['options'])!=set(DEFAULTS[data['key']]):
                raise ValueError('Unexpected settings.')
            if not LOCK.acquire(False):
                return self.reply({'error':'A render is already running.'},409)
            try:
                folder=WORK/uuid.uuid4().hex
                folder.mkdir(parents=True)
                JOB.clear()
                JOB.update(id=folder.name,key=data['key'],preview=data['preview'],state='busy',stage='Preparing frames')
                threading.Thread(target=worker,args=(data,folder),daemon=True).start()
            except Exception:
                LOCK.release()
                raise
            self.reply(JOB.copy())
        except (ValueError,TypeError,KeyError) as e:
            self.reply({'error':str(e)},400)

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        route=urlsplit(self.path).path
        if route=='/data':
            names=set(SOURCES.values())|{'train-jump-de','train-jump-explainer-en','train-jump-explainer-de'}
            available=[s for s in names if (RENDERS/(s+'.mp4')).is_file()]
            return self.reply(dict(defaults=DEFAULTS,sources=SOURCES,available=available,
                                   profile=profile(),exports=exports(),job=JOB.copy()))
        if route=='/job':
            return self.reply(JOB.copy())
        if route=='/':
            path=WEB/'index.html'
        elif re.fullmatch(r'/[a-z]+\.(jpg|css|js)',route):
            path=WEB/route[1:]
        elif re.fullmatch(r'/video/[a-z-]+\.mp4',route) and Path(route).stem in (
                set(SOURCES.values())|{'train-jump-de','train-jump-explainer-en','train-jump-explainer-de'}):
            path=RENDERS/Path(route).name
        elif re.fullmatch(r'/output/[a-f0-9]{32}/(preview\.jpg|[a-z]+-(en|de)\.(mp4|srt))',route):
            path=WORK/route.split('/')[2]/Path(route).name
        else:
            return self.send_error(404)
        if not path.is_file():
            return self.send_error(404)
        size=path.stat().st_size
        start,end=0,size-1
        byte_range=self.headers.get('Range')
        if byte_range:
            m=re.fullmatch(r'bytes=(\d+)-(\d*)',byte_range)
            if not m:
                return self.send_error(416)
            start=int(m[1])
            end=min(end,int(m[2] or end))
            if start>end:
                return self.send_error(416)
        self.send_response(206 if byte_range else 200)
        self.send_header('Content-Type',mimetypes.guess_type(path.name)[0] or 'application/octet-stream')
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Length',str(end-start+1))
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        if byte_range:
            self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.end_headers()
        with path.open('rb') as src:
            src.seek(start)
            remaining=end-start+1
            try:
                while remaining>0:
                    part=src.read(min(remaining,256*1024))
                    if not part:
                        break
                    self.wfile.write(part)
                    remaining-=len(part)
            except (BrokenPipeError,ConnectionResetError):
                pass


PROFILE_LOCK=threading.Lock()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    server=ThreadingHTTPServer(('127.0.0.1',parser.parse_args().port),Handler)
    print(f'mmUltra Studio  http://127.0.0.1:{server.server_port}',flush=True)
    server.serve_forever()
