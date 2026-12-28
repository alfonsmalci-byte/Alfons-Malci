#!/usr/bin/env python3
"""Read-only narrow code/seal comparison, not approval of any candidate.
No network, package install, hidden writes, imports of Luna or output of code,
unknown names, secrets, data, models or personal paths. Hash only the pinned
public source names and manifest-listed safe Python/Shell paths. Never walk
unknown directories. Legacy manifests may include other languages: PARTIAL
is deliberately inconclusive, not corruption. A py-only match is not a gate.
"""
import os,sys,stat,hashlib,json,fcntl,re
from contextlib import ExitStack
from pathlib import Path
PRODUCT={"automejora_luna.py":"8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd","gestor_keys_luna.py":"4f963ec4a26504ffdb0fe39a91669627a1bedcd147c96e2823a0ace200d7d4ee","inventario_luna.py":"f8a844246be5862a7ae8cf6852dbac9eb4d68945d44982be7e156defe1c7edb8","luna.py":"904589b6085d8bb86e07e04e25b51bfb9a8e2bf0b4509a088e163f75cc800d2c","luna_actualizador_motor.py":"2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e","luna_agente.py":"ad264a196bc9b013cad7eefa0182630a2b4a4b0cdc116d1be1c9b5323f2860e1","luna_aprendizaje.py":"a9a975400d7027df52eb37abf3727d88b114bed4221a756b30df465d0cad5428","luna_auditoria_capacidades.py":"823afe6ecea28ab8abd7600816bc1741f56acf179c1ecc01879f2d18efa58532","luna_auto_updater.py":"1a9a0c0f99f2d8739903ad43edd1668328b8bc57aa19e2a7f80ae724e523c18d","luna_autoconfiguracion.py":"6a0b234d9c5b1f4e859808fa89641f6d607c8af572fc65023c5144295a875327","luna_canal_entrega.py":"000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31","luna_cerebro_local.py":"6a312bb3364530cecaa0a7351e1fd7bef69afae35307712ed9fd396041b73c7d","luna_ciclos.py":"40848cb93296df18eccb18c0f10cb27581dacaaaddbb1fc3a123a08dbd46ff23","luna_cognicion.py":"7918aee60a08ef5bca5c0c729c73cbdb35b09096a5f970e251b97b3d20a2e502","luna_conocimiento.py":"9ac95ae13fadf8b71bf0c49a500ee2835608873c00086f5bf5e4f4b638f964a1","luna_continuacion.py":"5c5e150aba67a6a5275a931c56671166f0e4a913cc5187e86684e02725363d90","luna_control.py":"53282cfb291a81972b3e0fc881fd7f14c3eb735a41de9c5b68b807f3ca9763d9","luna_curiosidad.py":"f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9","luna_decisiones.py":"943466ef52b24766bda17bb24365a048b277108c4281a0c065e1ca8bc13c79a2","luna_divisas.py":"edf40230cb4681e19889a2f8d330ce670707a6bd4057c047ed35a9d8e5512a0d","luna_experiencia.py":"60cc8d521d1a464945b6fdc3b6497e4e5dab70848a61f0bd541672e6a9e5c12f","luna_herramientas_v10.py":"2221ae27c8692646b093d0e37084c0b9e2f5d903b5fdd2d441c5673bd9753c3c","luna_ideas.py":"07af1c0881a219ee2be3e7f476c84a5d1dfcc77e06ef4a47333be5c34708d6dd","luna_integracion.py":"1d87113f3eb59edf40928262f116b9c1dede9926250553493f2a60c9a5245ab5","luna_master_system.py":"1d51dd775ee16d1460fa4bc812f11f8ecc2b79f437594601bc07d4b463bbae97","luna_mejora_continua.py":"bec92af46b8d2ca485592d1a211d8a7569f3edad69a05a46f9922928c6dd37f4","luna_metacognicion.py":"3c58637750e0d48c4cbf8c85cff1c72eaad7a5d84fb6152b08143b3bd287cc9a","luna_navegacion.py":"45fb76a8c8f21edfb39a9ee221e18c4d92f0e86f93ed9c9489fe9de3e4c17aeb","luna_objetivos.py":"d447da58056c74ec12d4c99c10535475c9de7b3f657be56fdba23aa2dc5f5b3c","luna_ocr.py":"2a7cb8330d674007b8847f319fbedbcb0a872e28fb9f56e6d97d1736de32d2a7","luna_optimizacion.py":"4db8ba0d8818deab0849e97cb6c96416f18c78780aec68f33ff27d79b81510d0","luna_prediccion.py":"c8a54724e487cb2fead4ea939101ad3c12492f62175374322112fcd68d8b407b","luna_recuperacion_datos.py":"bc49ded26115fe245684f2f03448912eaaa17f472bb874489298b85e26e3808b","luna_recursos.py":"f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9","luna_relaciones.py":"7b9e0d2c6bc1fac97cd90f173c3018de412a16be28bafcec01b8246219e1966c","luna_reparacion_segura.py":"245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1","luna_reparador_integral.py":"3a0798cc793d94fe875fa8a3726c9d4505576c87df74a464bf7e4b80c2bdd365","luna_resolver.py":"03f27d893383c6bcbdac5e40876007a0b29b64ac34509073e2435ba2baaa1d35","luna_semantica.py":"f8f2a5547944542be17164c9ac9de69c95fb1dc7083ad67ab042bbf0b2818074","luna_sistema.py":"0c938136d2c0e1d7cb49a70a3854ccff44aedbccc031e0e00e5078e65ad213ea","luna_soluciones.py":"c887962d7e8f99049e69660446410d2a4fc35de1c1a9f67c24cefc29effdd6ae","luna_texto_web.py":"f5dc6576de027dc50fecf4f8d42f5f5b1d7ed727049b9b4a7a91e9f2d6db94b6","luna_verificador.py":"9e958ecb70ff610b3628425727f7adadf583b251da2776e96f14491282fea9e6","luna_voz_local.py":"515757a58679c078d3adcadaba1744bb0b279976351e08eea48068aae3180be8","luna_web_avanzada.py":"8f98eb1e1417deb524c6fb416304787229959bdf9bf1ccdf1486f406ebe8825f","luna_web_real.py":"dedb2bbf80a2ef8d660d9495a2201f3ac72547f3d10e987d92506ace3bb040f3","memoria_avanzada_luna.py":"afd88312e82df0d29af44461ff9df31f31d8fd791f2e5f8d4d62b144e6abfea2","nube_luna.py":"feb1d0ac28b6e6d490dc61c16199a51cb1863c31ca189da925faab97d7db2f1d","poliglota_luna.py":"2618d5c8910da4077aefd51608f316e1c0293355f5ec3df7a05e951be8602a82","sabiduria_luna.py":"c5f02c1b2ea3cee7db63bf1b7b505413c3ae7f520e211b38dfa71752e229fd31","telegram_luna.py":"b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808","viajes_luna.py":"87e910d7948da9c3c696031312fa9dd0f03f080b1cb0b057a30585b19c6e2d75"}
FIXTURE={"test_automejora_luna.py":"b9206cda6139f11c718bb3a5c7162593d28ff6eb18ab70856992e565ba4c8a00","test_gestor_keys_luna.py":"fb648a9cd46ba66625464040e7675af00a1f4fa3723e0da1ea5aefa0ed836949","test_inventario_luna.py":"0706e10d034f5d0a3bd45d3aeba12c81188963b9ba0133886ee379df1b276c3f","test_luna_agente.py":"b84fd58f9ea656a4e8bb76909068c6b5929ed885ce52102874f43957befe8c82","test_luna_aprendizaje_804.py":"c5094110d62003e73c986e70e1ca74bbd69b826d0f23f361ea590c12fc8d9c01","test_luna_aprendizaje_814.py":"9b73a555420c1da2ccc8af76ebf6cd37201510d46402deb2ac0cf0fe4dbbdcaf","test_luna_auditoria_838.py":"46cc1040a75abf62815bdf8e7b46e9c377ec7116423e02559c8e905d91cff346","test_luna_autoconfiguracion_842.py":"4f97e5d05d6f9bc8fb19222e0853ca31dd1020bc4d7bd45cb2f50d87a1e7152a","test_luna_busqueda.py":"91ffee72fde8e54ed73dd4303d60f42aadf72c1da1948e8fbb023d0b8d24f2e6","test_luna_busqueda_835.py":"8d06134b9c20151cb137af4bab0e604c33f7af6efb19e099ee7b4fc425e379f5","test_luna_canal_836.py":"9a2c535661e2fa6c5bc3c1c5da435a67c505c51d72b6ef4934b4d421ad7dd571","test_luna_canal_control_837.py":"86e6e7a589bd06d2535cd2c53bcd73425c29225234f9c2e2a27acebc1702c79c","test_luna_cerebro_808.py":"0e8868f0ee3440cb46a2d5efa10e4f807f84de7377ee143b045429bd063f0914","test_luna_ciclos_816.py":"14a5f88161fe6748172a70d665c7cdac222d0c21ccbab44ef0168ba36787f25c","test_luna_cognicion_813.py":"cc6b849de92a32c4c89323b72b33833caa6608b26655f6a8913484e8c1d9996b","test_luna_comprension_web_833.py":"5fafa7f01786635eca665a423127fa8bd509650d5b3fdd2caf96257913c19eaa","test_luna_conocimiento_834.py":"ae760716a109fc53e99bd36dcb07120c6028e5046e84e9eff8b9f7019d001aa7","test_luna_continuacion_818.py":"ad1074e9bcdcdaed56607dfa54d5f554abc1eb3efde1974a38f2a6e436e50903","test_luna_control.py":"9fc5041d09f9455a939340867c6cdbf3ba3d08eb2010cfe71ec0e8be97a0fee9","test_luna_curiosidad_820.py":"114d5a68c222433a5aafbae5c318cb6927835ee5f2cbf6845a2334ee5b1ff8cb","test_luna_decisiones_817.py":"e22369890226ed58d0975ed440ea42deb9f4affb7a49ec4c0f95c0b11818d7b1","test_luna_eco_811.py":"a4440f51dd17a3a1ea957079757a4b58ca9f6496a53a032311be5bd856e5164d","test_luna_experiencia_815.py":"5e5859a4e55302a6a5a22696ee5e520e874cdbd72b625e5e88c9f53a6235ae47","test_luna_formato_829.py":"6937754a12d64fcae1a589a93f20ff06c9847421cfe0cd055e50af9eb85db540","test_luna_fotos_802.py":"413730381976a6d7811672758694408767013a28f7e7d4b9f2e660794d146221","test_luna_ideas_823.py":"321fd5a496f0c3c539d0c146ab13b4bf6466c8d317a8945a379b68e8c9045243","test_luna_identidad.py":"ca0dea96f69ee4530c684330d63141407c7294f5bc08721544a1c0ef2bef568e","test_luna_integracion_801.py":"45b80115a60f67c599f678cfb1ba45bcc6f93152eb32cd5a318ba898edd7890a","test_luna_integracion_825.py":"0ddf3e2b2f826e44bebe675fd8642ee0b429c3aff863fd9236687e32965b608c","test_luna_mejora_839.py":"d9d919e13ea29adda5840c75b6abe38433c8bbe3c8a3c37f66ea873972e6abbb","test_luna_metacognicion_819.py":"ccbe504bff9dc4a04da60930872b7979ee7371bd4c1dc385da0687acbe71f846","test_luna_modelos_809.py":"2f842ea8e299b13a324b64f1e73c8c72edaaabd4e5785b6d3ec5c58fcdedff38","test_luna_navegacion_807.py":"b0c13a41795549e0afebf382ebd91841a179f3a0313c96c9697691cf220683a3","test_luna_objetivos_821.py":"b781e3abbadffe85a5cfd871d18f879c57b662ea2fbefcd961745ece015af01a","test_luna_ocr.py":"5931a82b7596f019cee48e9e7a46d64c73324e23c20a4ca2eb3b5d771d9d1b13","test_luna_ocr_840.py":"f012caac233ab2d37c36899bc64a777e0aa60d9c32a74890589a04f85cad05d5","test_luna_ocr_841.py":"c78b9cd677e45d135754ef119b11a269508109c914263603a09e4d06515cb79d","test_luna_optimizacion_827.py":"fc95a8907bfd263609300da2af6f4403c1122509d5469d9f62d971b3e0f9bf22","test_luna_prediccion_830.py":"1bff7e39e173610ddf9586a4f5ad6a9d5fa937506a063b18b6b676214ad4e5f9","test_luna_razonar_803.py":"70c32579905fd078ead380f314e5ade129543290cdd38736bda98d37cb4cfa02","test_luna_recursos_812.py":"80b98a6224f87048732e5da46d5a1a7652a66dcf76623d28cd62be8eb0ce697c","test_luna_relaciones_828.py":"a5e2e4683eb79cff22ed172b5cd829fd44a4ae6eee7fea68de5b2710d2b80696","test_luna_rendimiento_810.py":"8e62e6fbd1a98ff924f29345f9e85efbb43c4a46c45273290fe40fdedeb4c3a4","test_luna_reparacion_826.py":"8af22301eb913b1bfd12fcd7755ee1f0f46efdc6332cf084e42ea5d6147c4708","test_luna_resolver_822.py":"4c8b962d5c60a4381fd1398e773ce6b04b6f31a6c26d052c195957410aed15aa","test_luna_respuesta_806.py":"baeac3cb0dc9735d9ecd01adc323d139d44c4f37935e3eaf310f98276bf94922","test_luna_semantica_824.py":"a405bd6b9e8f69f216ba88e4297b45273aaa077b57f5331cc7066c7761777964","test_luna_sistema.py":"71129f6dd05fd7066cf5bf86306674fb75499faaa7d5d3a5784d4901cd6e2265","test_luna_soluciones_831.py":"26cbdc39492cbf7c7da2c12d84516f636b4df358b77efdcb92951f960e26e0fb","test_luna_v10.py":"7df14cc1773f7f1c930bf6ec1814795a3c10bf380286c3cf9f7d9083c829775e","test_luna_verificador_805.py":"cba3c7a9e4a38b4186f1cdb6721a549ac2706560b7d0e87bfd550b22628c3366","test_luna_voz_recuperacion_843.py":"bb8fee6f7b99be3264eef0f87a09290512f78c3dbaf8ef79602ba17017607454","test_luna_web_avanzada_832.py":"15b8b468f3746339f1aefaf86ca320f6b7154ef96d45a0dbadd8655bd8a86de9","test_luna_web_real.py":"7bc71d9e82bfdb5008c149b5143a8161977c83dc9a5dc5aedc0cf0c4e5f4999b","test_memoria_avanzada_luna.py":"1a216d439d72e2f8d27c188d57b26547a970228226f991db8cb49c3e790a02c0","test_nube_luna.py":"5ab78a4e82266095bf7c44f0cc97377afe4ee400be6168c73d8dbb8224dbe4b9","test_poliglota_luna.py":"e30e215a28b122508e9e7e768c8f09ab79bb7a0da44dc44472047a83b966777b","test_sabiduria_luna.py":"cc3db6845acfe39abb0c80c826bedd040b8c6744a610218aa37a7e37f9ebc964","test_telegram_luna.py":"081c55ca4c2c11aa7f0809995f0508e62c8731a9a068e63d6dcfbbc7dd1a032c","test_viajes_luna.py":"a1682d65e7994383b4f6f84093418e852f1d6d81efe9ba41c508a8d22ea4b631"}
CANON_DIFF={"luna_recuperacion_datos.py":"8e2a0d9c8444c079cd4a9e19c45ce4d40ff3db8c4a01b963cdbc53f258399495","test_luna_voz_recuperacion_843.py":"1db8bb751b9c7cea937002d32691143173e43dd9ee9ceedd22f154954787284c"}
PREFIX=Path('/data/data/com.termux/files/usr')
HOME=PREFIX.parent/'home'
MAX_FILE=2*1024*1024
MAX_BYTES=32*1024*1024
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')
HEX=re.compile(r'[0-9a-f]{64}\Z')
VERSION=re.compile(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\Z')
EXCLUDED=set('build dist node_modules cache log logs resultados target tmp vendor __pycache__'.split())
PRIVATE=re.compile(r'(?:^|[_\-.])(?:env|secret|secrets|clave|claves|key|keys|token|tokens|password|contrase[nñ]a|credencial|credentials|privado|private)(?:$|[_\-.])',re.I)
class Invalid(ValueError): pass
def digest(m):
    return hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink)
def owned_dir(s):return stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and not s.st_mode&0o022
def owned_file(s):return stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022
def open_dir(name,parent=None):
    fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
    if not owned_dir(os.fstat(fd)):
        os.close(fd);raise Invalid()
    return fd
def read_file(parent,name,limit,budget=None):
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not owned_file(a) or not 0<=a.st_size<=limit:raise Invalid()
        if budget is not None:
            budget[0]+=a.st_size
            if budget[0]>MAX_BYTES:raise Invalid()
        raw=f.read(a.st_size+1)
        if len(raw)!=a.st_size or identity(a)!=identity(os.fstat(f.fileno())) or identity(a)!=identity(os.stat(name,dir_fd=parent,follow_symlinks=False)):raise Invalid()
        return raw,identity(a)
def private_safe(rel,expected):
    # The pinned 112 public basenames have priority over conservative names,
    # including known public gestor_keys_luna.py. Unknown entries cannot
    # bypass the path filter even if an old seal lists them.
    if rel in expected:return True
    parts=rel.split('/')
    return (len(parts)<=6 and all(NAME.fullmatch(x) and x not in EXCLUDED and not PRIVATE.search(x) for x in parts)
            and parts[-1].endswith(('.py','.sh')))
def path_read(root,rel,budget,expected):
    if not private_safe(rel,expected):raise Invalid()
    parts=rel.split('/')
    with ExitStack() as stack:
        cur=root
        dirs=[]
        for part in parts[:-1]:
            child=open_dir(part,cur);stack.callback(os.close,child)
            dirs.append((cur,part,child));cur=child
        raw,s=read_file(cur,parts[-1],MAX_FILE,budget)
        for parent,name,fd in dirs:
            if identity(os.stat(name,dir_fd=parent,follow_symlinks=False))!=identity(os.fstat(fd)):raise Invalid()
        return hashlib.sha256(raw).hexdigest(),s
def list_names(fd):
    found=set()
    with os.scandir(fd) as entries:
        for i,e in enumerate(entries):
            if i>=4096:raise Invalid()
            found.add(e.name)
    return found
def code_names(names):return {n for n in names if not n.startswith('.') and n.endswith(('.py','.sh'))}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise Invalid()
        out[k]=v
    return out
def invalid_constant(_):raise Invalid()
def manifest(fd):
    raw,s=read_file(fd,'manifest.json',262144)
    obj=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant)
    if not isinstance(obj,dict):raise Invalid()
    version=obj.get('version')
    fs=obj.get('files')
    if not isinstance(version,str) or not VERSION.fullmatch(version):raise Invalid()
    if not isinstance(fs,dict) or not 0<len(fs)<=600:raise Invalid()
    if not all(isinstance(k,str) and 0<len(k)<=768 and not k.startswith('/') and '\\' not in k and all(x not in ('','.','..') for x in k.split('/')) and isinstance(v,str) and HEX.fullmatch(v) for k,v in fs.items()):raise Invalid()
    return version,fs,s
def path_snapshot(root,rel,expected):
    if not private_safe(rel,expected):raise Invalid()
    parts=rel.split('/')
    with ExitStack() as stack:
        cur=root
        for part in parts[:-1]:
            child=open_dir(part,cur);stack.callback(os.close,child);cur=child
        return identity(os.stat(parts[-1],dir_fd=cur,follow_symlinks=False))
def lock_existing(root,name):
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=root)
    try:
        s=os.fstat(fd)
        if not owned_file(s):raise Invalid()
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if identity(s)!=identity(os.stat(name,dir_fd=root,follow_symlinks=False)):raise Invalid()
        return fd
    except BaseException:
        os.close(fd);raise
def classify(got,expected):
    return (sum(got.get(k)==v for k,v in expected.items()),sum(k not in got for k in expected),sum(k in got and got[k]!=v for k,v in expected.items()))
def examine(root,product=PRODUCT,fixture=FIXTURE,canon_diff=CANON_DIFF):
    expected={**product,**fixture}
    canon={**expected,**canon_diff}
    assert len(expected)<=600 and set(product).isdisjoint(fixture) and set(canon)==set(expected)
    with ExitStack() as stack:
        d=open_dir(root);stack.callback(os.close,d)
        locks=[]
        for name in ('.luna_canal.lock','.luna_automejora.lock'):
            fd=lock_existing(d,name);stack.callback(os.close,fd);locks.append((name,fd))
        # Never open an installation journal. A pending transaction precludes
        # comparison; its contents and paths are not needed.
        names=list_names(d)
        if '.luna_transaccion_actualizacion.json' in names:raise Invalid()
        top=code_names(names)
        if len(top)>600:raise Invalid()
        got={};snap_live={};live_budget=[0]
        # Only known public flat filenames before inspecting the seal.
        for n in sorted(top & set(expected)):
            got[n],snap_live[n]=path_read(d,n,live_budget,expected)
        seal_state='NO_COMPROBADO';live_state='NO_COMPROBADO';vers='NO_COMPROBADA'
        count_py=count_sh=count_other=0
        excluded=0;seal_extra=0;seal_unread=live_unread=0
        seal_map={};manifest_map={};copy_snap={}
        seal_digest=manifest_digest='NO_COMPROBADO'
        sfd=None;mstamp=None;seal_names=None
        if '.luna_last_good' in names:
            try:
                sfd=open_dir('.luna_last_good',d);stack.callback(os.close,sfd)
                seal_names=list_names(sfd)
                vers,manifest_map,mstamp=manifest(sfd)
            except (ValueError,TypeError,RecursionError):
                seal_state='INVALIDO';manifest_map={};sfd=None
            except OSError:
                seal_state='NO_COMPROBADO';manifest_map={};sfd=None
        if manifest_map:
            count_py=sum(k.endswith('.py') for k in manifest_map)
            count_sh=sum(k.endswith('.sh') for k in manifest_map)
            count_other=len(manifest_map)-count_py-count_sh
            eligible={k:v for k,v in manifest_map.items() if private_safe(k,expected)}
            excluded=len(manifest_map)-len(eligible)
            seal_extra=len(seal_names-{'manifest.json'}-{k.split('/')[0] for k in manifest_map})
            copy_budget=[0];bad_copy=False;bad_live=False
            for n,h in sorted(eligible.items()):
                try:
                    v,t=path_read(sfd,n,copy_budget,expected);seal_map[n]=v;copy_snap[n]=t
                    bad_copy|=v!=h
                except FileNotFoundError:bad_copy=True
                except (OSError,ValueError):seal_unread+=1
                try:
                    if n not in got:
                        got[n],snap_live[n]=path_read(d,n,live_budget,expected)
                    bad_live|=got[n]!=h
                except FileNotFoundError:bad_live=True
                except (OSError,ValueError):live_unread+=1
            if list_names(sfd)!=seal_names or identity(os.stat('manifest.json',dir_fd=sfd,follow_symlinks=False))!=mstamp or identity(os.stat('.luna_last_good',dir_fd=d,follow_symlinks=False))!=identity(os.fstat(sfd)):raise Invalid()
            for n,t in copy_snap.items():
                if path_snapshot(sfd,n,expected)!=t:raise Invalid()
            seal_state='DIFIERE' if bad_copy else 'PARCIAL' if excluded or seal_unread or seal_extra else 'IGUAL_MANIF'
            live_state='DIFIERE' if bad_live or top-set(manifest_map) else 'PARCIAL' if excluded or live_unread else 'IGUAL_MANIF'
            # Aggregate hashes exclude contents of paths not approved to read.
            # Report partial rather than misleading digest of a subset.
            if not excluded and not seal_unread and len(seal_map)==len(manifest_map):
                seal_digest=digest(seal_map)
            if not excluded:manifest_digest=digest(manifest_map)
        # Recheck source identity and lock identity before releasing both.
        now=list_names(d)
        if code_names(now)!=top or '.luna_transaccion_actualizacion.json' in now or ('.luna_last_good' in now)!=('.luna_last_good' in names):raise Invalid()
        for n,t in snap_live.items():
            if path_snapshot(d,n,expected)!=t:raise Invalid()
        for name,fd in locks:
            if identity(os.stat(name,dir_fd=d,follow_symlinks=False))!=identity(os.fstat(fd)):raise Invalid()
        final=os.stat(root,follow_symlinks=False);opened=os.fstat(d)
        if not owned_dir(final) or (final.st_dev,final.st_ino)!=(opened.st_dev,opened.st_ino):raise Invalid()
        public={k:v for k,v in got.items() if k in expected}
        missing=set(expected)-set(public)
        changed={k for k in public if public[k]!=expected[k]}
        py={k:v for k,v in got.items() if '/' not in k and k.endswith('.py')}
        py_names={k for k in top if k.endswith('.py')};sh_names=top-py_names
        exact='VARIANTE_PY' if public==expected else 'CANONICA_PY' if public==canon else 'OTRA'
        if exact!='OTRA' and py_names!=set(expected):exact=exact.replace('_PY','_SUBCONJ')
        spublic={k:v for k,v in seal_map.items() if k in expected}
        sexact='VARIANTE_112' if spublic==expected else 'CANONICA_112' if spublic==canon else 'OTRA_O_PARCIAL' if manifest_map else 'NO_COMPROBADA'
        fmt=lambda x:'/'.join(map(str,x))
        short=lambda a:','.join(sorted(a)[:6])+(',+%d'%(len(a)-6) if len(a)>6 else '') if a else '-'
        topmap={k:got[k] for k in top if k in got}
        return [
            'BASE='+exact+' PROD='+fmt(classify(public,product))+' QA='+fmt(classify(public,fixture))+' PY='+str(len(py_names))+' SH='+str(len(sh_names))+' EXTRA_PY='+str(len(py_names-set(expected)))+' EXTRA_SH='+str(len(sh_names)),
            'SELLO='+seal_state+' VIVO='+live_state+' VERSION='+vers+' MANIF='+str(len(manifest_map))+' PY='+str(count_py)+' SH='+str(count_sh)+' OTROS='+str(count_other)+' EXCLUIDOS='+str(excluded)+' EXTRA_COPIA='+str(seal_extra)+' NO_LEIDOS='+str(seal_unread)+'/'+str(live_unread),
            'MAPA_PY='+ (digest(py) if set(py)==py_names else 'PARCIAL')+' MAPA_VIVO='+ (digest(topmap) if set(topmap)==top else 'PARCIAL'),
            'BASE_SELLO='+sexact+' MAPA_SELLO='+seal_digest+' MAPA_MANIF='+manifest_digest,
            'FALTAN='+short(missing)+' CAMBIAN='+short(changed)+' EXTRAS_NO_LEIDOS='+str(len(top-set(topmap)))]
def main():
    if (not sys.flags.isolated or not sys.dont_write_bytecode or not hasattr(os,'getuid') or os.getuid()<10000
        or os.environ.get('HOME')!=str(HOME) or os.environ.get('PREFIX')!=str(PREFIX)):
        print('TERMUX=NO_COMPROBADO');return 2
    try:
        if not Path(sys.executable).resolve().is_relative_to(PREFIX.resolve(strict=True)):raise Invalid()
        home=HOME.resolve(strict=True)
        lines=examine(home/'luna')
    except BlockingIOError:
        print('CONTROL=OCUPADO NO_SE_MODIFICO_NADA');return 1
    except (OSError,ValueError,TypeError,RecursionError,AttributeError):
        print('CONTROL=NO_COMPROBADO NO_SE_MODIFICO_NADA');return 1
    print('\n'.join(lines));return 0
if __name__=='__main__':raise SystemExit(main())
