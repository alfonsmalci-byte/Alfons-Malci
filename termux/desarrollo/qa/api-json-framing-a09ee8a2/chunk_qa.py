"""Independent QA only: strict bounded HTTP chunked subset, not a Luna install."""
import http.client
import io
import json
import re
import resource
import statistics
import time

class InvalidFraming(ValueError):
    pass

_TOKEN = rb"[!#$%&'*\-.^_`|~0-9A-Za-z]+"
_TRAILER = re.compile(rb"(" + _TOKEN + rb"):[\t\x20-\x7e\x80-\xff]*")
_FORBIDDEN = {b'content-length', b'transfer-encoding', b'content-encoding', b'content-range', b'trailer', b'host', b'connection', b'authorization', b'proxy-authorization'}

def strict_chunks(fp, limit):
    """Prototype: no chunk extensions; bounded framing, strict terminators."""
    out = bytearray()
    count = 0
    def line(maximum):
        data = fp.readline(maximum + 1)
        if len(data) > maximum or not data.endswith(b'\r\n'):
            raise InvalidFraming('line')
        return data[:-2]
    while True:
        size = line(18)
        if not re.fullmatch(rb'[0-9A-Fa-f]{1,16}', size):
            raise InvalidFraming('size')
        n = int(size, 16)
        if n == 0:
            total = 0
            for _ in range(65):
                item = line(8192)
                total += len(item) + 2
                if total > 16384:
                    raise InvalidFraming('trailers')
                if not item:
                    return bytes(out)
                match = _TRAILER.fullmatch(item)
                if not match or match[1].lower() in _FORBIDDEN:
                    raise InvalidFraming('trailer')
            raise InvalidFraming('trailers')
        count += 1
        if count > 8192 or n > limit - len(out):
            raise InvalidFraming('limit')
        data = fp.read(n)
        if len(data) != n or fp.read(2) != b'\r\n':
            raise InvalidFraming('body')
        out.extend(data)

class Socket:
    def __init__(self, raw):
        self.fp = io.BytesIO(raw)
    def makefile(self, *args, **kwargs):
        return self.fp

def response(body):
    r = http.client.HTTPResponse(Socket(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n' + body))
    r.begin()
    return r

def main():
    body = b'{"ok":true}'
    prefix = b'B\r\n' + body
    valid = [prefix+b'\r\n0\r\n\r\n', prefix+b'\r\n0\r\nX-Test: yes\r\n\r\n', b'5\r\n'+body[:5]+b'\r\n6\r\n'+body[5:]+b'\r\n00\r\n\r\n']
    invalid = {
        'missing_blank':prefix+b'\r\n0\r\n',
        'missing_blank_after_trailer':prefix+b'\r\n0\r\nX-Test: yes\r\n',
        'bad_chunk_delimiter':prefix+b'XX0\r\n\r\n',
        'bad_trailer':prefix+b'\r\n0\r\nbad\r\n\r\n',
        'lf_only':b'B\n'+body+b'\r\n0\n\n',
        'truncated_chunk':prefix+b'\r\n',
        'truncated_final_line':prefix+b'\r\n0',
        'plus_size':b'+B\r\n'+body+b'\r\n0\r\n\r\n',
        'space_size':b' B\r\n'+body+b'\r\n0\r\n\r\n',
        'forbidden_trailer':prefix+b'\r\n0\r\nContent-Length: 11\r\n\r\n',
        'unsupported_extension':b'B;x=y\r\n'+body+b'\r\n0\r\n\r\n',
        'too_many_chunks':b'1\r\na\r\n'*8193+b'0\r\n\r\n',
        'oversized_declared':b'1000001\r\n',
        'too_many_trailers':prefix+b'\r\n0\r\n'+b'X: a\r\n'*65+b'\r\n',
        'oversized_trailer':prefix+b'\r\n0\r\nX: '+b'a'*8192+b'\r\n\r\n',
    }
    accepted = []
    for name, wire in invalid.items():
        try:
            with response(wire) as r:
                if json.loads(r.read(16*1024*1024+1)) == {'ok':True}:
                    accepted.append(name)
        except (ValueError,http.client.HTTPException):
            pass
        try:
            with response(wire) as r:
                strict_chunks(r.fp,16*1024*1024)
        except InvalidFraming:
            pass
        else:
            raise AssertionError(name)
    for wire in valid:
        with response(wire) as r:
            assert strict_chunks(r.fp,len(body)) == body
    samples=[]
    for i in range(1000):
        b=json.dumps({'i':i,'text':'Përshëndetje ñ €'},ensure_ascii=False).encode()
        wire=f'{len(b):X}\r\n'.encode()+b+b'\r\n0\r\n\r\n'
        start=time.perf_counter_ns()
        with response(wire) as r:
            assert strict_chunks(r.fp,len(b))==b
        samples.append((time.perf_counter_ns()-start)/1e6)
        with response(wire) as r:
            try:
                strict_chunks(r.fp,len(b)-1)
            except InvalidFraming:
                pass
            else:
                raise AssertionError('limit')
    print('stdlib accepted JSON:',len(accepted),accepted)
    print('strict prototype:',len(invalid)+len(valid)+2000,'PASS')
    print('p50/p95 ms:',round(statistics.median(samples),4),round(sorted(samples)[949],4),'peak RSS KiB:',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__ == '__main__':
    main()
