"""One disposable local HTTPS fixture. Never bind to a non-loopback address."""
import argparse,ssl,http.server,sys
POS=b'<html><head><title>QA inline</title></head><body><span id="r">pending</span><script>document.getElementById("r").textContent=String(7*13)</script></body></html>'
CLICK=b'<html><head><title>QA click</title></head><body><span id="r">pending</span><button id="go">Go</button><script>document.getElementById("go").addEventListener("click",()=>document.getElementById("r").textContent=String(6*7))</script></body></html>'
EXTERNAL=b'<html><head><title>QA external</title></head><body><span id="r">pending</span><script src="https://inline.example.invalid/never"></script></body></html>'
INFINITE=b'<html><head><title>QA infinite</title></head><body><span id="r">pending</span><script>while(true){}</script></body></html>'
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        print('GET',self.path,flush=True)
        if self.headers.get('Host') not in ('inline.example.invalid','inline.example.invalid:443') or self.headers.get('Cookie') or self.headers.get('Authorization'):
            self.send_error(403);return
        target={'/redirect':'/positive','/cross':'https://other.example.invalid/never','/queryredirect':'/positive?x=1'}.get(self.path)
        if target:
            self.send_response(302);self.send_header('Location',target);self.send_header('Content-Length','0');self.end_headers();return
        page={'/positive':POS,'/click':CLICK,'/external':EXTERNAL,'/wrong-mime':POS,'/too-large':b'x'*60001,'/infinite':INFINITE}.get(self.path)
        if page is None:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type','text/plain' if self.path=='/wrong-mime' else 'text/html; charset=utf-8');self.send_header('Content-Length',str(len(page)));self.end_headers()
        try:self.wfile.write(page)
        except (BrokenPipeError,ConnectionResetError,ssl.SSLError):pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cert');p.add_argument('key');a=p.parse_args()
    with http.server.ThreadingHTTPServer(('127.0.0.1',8443),Handler) as server:
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(a.cert,a.key);server.socket=ctx.wrap_socket(server.socket,server_side=True)
        print('FIXTURE_READY',flush=True);server.serve_forever()
