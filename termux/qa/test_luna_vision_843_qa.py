import base64,json,struct,tempfile,time,unittest,zlib
from pathlib import Path
from unittest.mock import patch
import test_luna_autoconfiguracion_842 as qa842
import luna_autoconfiguracion as a
import luna_auditoria_capacidades as audit

class Vision843QA(unittest.TestCase):
    def exercise(self, response):
        real_pixels=[]
        probes=[]
        colors=('rojo','verde','azul','verde','azul')
        lookup={v:k for k,v in a._COLORES}
        def provider(url, **kw):
            if url.endswith('/key'):return {'data':{'is_free_tier':True}}
            if url.endswith('/models'):return {'data':[{'id':'openrouter/free'}]}
            body=kw['cuerpo'];probes.append(body)
            msg,=body['messages']; content=msg['content']
            if isinstance(content,str):
                assert content == 'Responde únicamente con el número 7.'
                value='7'
            else:
                prompt,image=content
                assert 'izquierda a derecha' in prompt['text']
                prefix,png=image['image_url']['url'].split(',',1)
                assert prefix=='data:image/png;base64'
                png=base64.b64decode(png,validate=True)
                assert png[:8]==b'\x89PNG\r\n\x1a\n'
                width,height,*_=struct.unpack('!2I5B',png[16:29])
                length,kind=struct.unpack('!I4s',png[33:41])
                assert kind==b'IDAT' and (width,height)==(160,160)
                pixels=zlib.decompress(png[41:41+length])
                row=80*(width*3+1)+1
                real_pixels.extend(lookup[tuple(pixels[row+3*x:row+3*x+3])] for x in (16,48,80,112,144))
                value=response(real_pixels)
            return {'choices':[{'message':{'content':value},'finish_reason':'stop'}]}
        with tempfile.TemporaryDirectory() as t,patch('luna_cerebro_local.modo',return_value='nube'):
            p=Path(t)/'estado.json'
            m=qa842.Config842().motor(provider);salud=m.comprobar_salud()
            with patch.object(a,'ruta_estado',return_value=p),patch.object(a.secrets,'choice',side_effect=[(k,dict(a._COLORES)[k]) for k in colors]):
                a.sonda_periodica(m,salud);a.sonda_periodica(m,salud)
                result=a.evidencia_sonda()
                self.assertNotIn('fake-key',p.read_text())
                self.assertNotIn('data:image',p.read_text())
        self.assertEqual(tuple(real_pixels),colors)
        self.assertEqual(len(probes),2)
        for body in probes:
            self.assertEqual(body['model'],'openrouter/free')
            self.assertEqual(body['provider']['max_price'],{'prompt':0,'completion':0})
        return result['vision']

    def test_exact_from_png(self):
        self.assertEqual(self.exercise(lambda px: ', '.join(px)),'aprobada')
    def test_wrong_order_and_constant(self):
        for callback in (lambda px: ','.join(reversed(px)),lambda _: 'rojo',lambda _: 'rojo,'*4+'rojo'):
            with self.subTest(callback=callback):
                self.assertEqual(self.exercise(callback),'fallo')
    def test_old_approval_no_longer_valid_without_resetting_budget(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p=root/'estado.json';now=time.time()
            rows=[{'nombre':'Visión de modelos externos','estado':'ok','detalle':'generico'},
                  {'nombre':'OCR local','estado':'fallo','detalle':'LLINH'},
                  {'nombre':'OCR línea única','estado':'fallo','detalle':'LLINH'}]
            q=root/audit.ARCHIVO;q.write_text(json.dumps({'version':audit.NUCLEO_VERSION,'estado':'terminada','casos':rows}))
            state={'epoch':now,'estado':'aprobada','vision_epoch':now,'vision_estado':'aprobada'}
            p.write_text(json.dumps(state))
            with patch.object(a,'ruta_estado',return_value=p),patch('luna_cerebro_local.modo',return_value='nube'):
                self.assertEqual(a.evidencia_sonda(),{'texto':'aprobada'})
                def never(*args,**kw):self.fail("la actualización adelantó la sonda")
                m=qa842.Config842().motor(never);m._catalogos_confirmados['openrouter']=(0,['openrouter/free'])
                a.sonda_periodica(m,{'openrouter':(True,'ok')})
                f,*ocr=audit.estado(root)['casos']
                self.assertEqual((f['nombre'],f['estado']),('Sonda sintética de visión OpenRouter','pendiente'))
                self.assertEqual(ocr,rows[1:])
                state['vision_protocolo']=2;p.write_text(json.dumps(state))
                self.assertEqual(audit.estado(root)['casos'][0]['estado'],'ok')
                self.assertEqual(audit.estado(root)['casos'][1:],rows[1:])
