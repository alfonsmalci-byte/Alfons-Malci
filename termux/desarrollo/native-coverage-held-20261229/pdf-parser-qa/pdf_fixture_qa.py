import zlib

def make_pdf(contents,compressed=True):
 """Real minimal PDFs, no external content, fonts or images."""
 objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
 kids=[]
 for item in contents:
  page=len(objects)+1;stream=page+1;kids.append(page)
  objects.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {stream} 0 R >>'.encode())
  data=zlib.compress(item) if compressed else item
  objects.append(b'<< /Length '+str(len(data)).encode()+(b' /Filter /FlateDecode' if compressed else b'')+b' >>\nstream\n'+data+b'\nendstream')
 objects[1]=b'<< /Type /Pages /Kids ['+b' '.join(f'{n} 0 R'.encode() for n in kids)+b'] /Count '+str(len(kids)).encode()+b' >>'
 raw=b'%PDF-1.4\n';offsets=[0]
 for i,obj in enumerate(objects,1):offsets.append(len(raw));raw+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
 x=len(raw);n=len(objects)+1;raw+=f'xref\n0 {n}\n0000000000 65535 f \n'.encode()+b''.join(f'{v:010d} 00000 n \n'.encode() for v in offsets[1:])+f'trailer\n<< /Size {n} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n'.encode()
 return raw

def content(text):return b'BT /F1 20 Tf 50 700 Td ('+text+b') Tj ET'
