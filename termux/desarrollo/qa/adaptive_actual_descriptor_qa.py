#!/usr/bin/env python3
"""HELD EVAL only: conditional actual-device descriptor, never installer.
No production CLI, no provider, no phone action, no private paths/hashes
printed or sent. The trusted caller owns both authenticated existing locks
and a private disposable stage OUTSIDE Luna. All live reads are bounded
known code or explicitly checked legacy code-tree entries. Caller must
revalidate the exact receipt under the same lock as eventual authorization.
"""
from __future__ import annotations
import ast,hashlib,json,os,re,stat,subprocess,sys,tempfile
from dataclasses import asdict,dataclass,replace
from pathlib import Path
import adaptive_managed_stage_qa as a
import adaptive_lifecycle_seal_qa as g
import adaptive_ocr_preflight_qa as o

# Reviewed public exact hash provenance; BASE_LF0..3 only, no ALT/DESTINO.
# Extra catalog contains 13 historical names, only two distinct shell names.
# No synthesized fixtures or unknown filenames are authorized.
VARIANTS={"gestor_keys_luna.py":["11859fe55282d58e4d9e6dedeb1702c635c64905be85ceaf748eb9986895645b","e38096c38341926faedca80009be78510453153018a495eeade253d3f1d4939c","4f963ec4a26504ffdb0fe39a91669627a1bedcd147c96e2823a0ace200d7d4ee","3f5b2d5a97248a8bf3ff1e840a4d2c23a0d46adaaeaa24c2eaec5eafdfb5aebd"],"inventario_luna.py":["7bb336138c3bb3b1c412e9f4e6be67a9b314972d797d12b9f41c6d75b903ec20","db2b1fccfc07f21d45c11efd296da36a3103044520036350a0fec02315371456","f8a844246be5862a7ae8cf6852dbac9eb4d68945d44982be7e156defe1c7edb8","fbbca012d221fb55756b46ee2f9b12d69599a374eef06b9fd8de7e27ae74621d"],"luna_master_system.py":["3a67bd149db048116e7bfc404636177d7ca6d80cc7bc21dff006ece6a6e55f92","1d51dd775ee16d1460fa4bc812f11f8ecc2b79f437594601bc07d4b463bbae97","a5fc8646b4282f98301396a3cf8d6309c0bcced18ae597350fd70d8dc13f785a","b6b3aa8ea445cdcba54130c40b5170b904275a557756ff786346648a7d1e0c28"],"nube_luna.py":["110f48a9d24af7b295ec576828e32cdec4f77c1000b3e3791eff0f8e7fb8ab9e","8363407191a8cf8d6633894a03924266829f3e51daf31221eba6e03b0a14de4f","feb1d0ac28b6e6d490dc61c16199a51cb1863c31ca189da925faab97d7db2f1d","b71651190ff169a950d7757c0ba9216f92f6cdd78ebbbb9839b0866e5b0ab2a1"],"viajes_luna.py":["bdd80c50542b27d23991cda8b54759b5de08796c122e92d90dc8c32a3e16c1a9","8945d440f6c6414cd10cba84383aebaafa67ab9748e4728c272c33124303c22a","87e910d7948da9c3c696031312fa9dd0f03f080b1cb0b057a30585b19c6e2d75","bd084606bfdb3d62bd8cfab4e913501f26c5f544017a506eab39002423b013b8"]}
EXTRAS={"cerebro_local_luna.py":["5f73de62a4e52ac177face2fe4b0f37b2eb7414be6af98234aa740eeb0a6f802","ca2cbd3ba7e52a9c9f0532760ee81b1f5d85b81345aaee5247afc4fda1aa387e","534af8308240967ec65b823ca9e8e2c995fabce26a90a60dbbd7f9c5582098c4","2793abfde25225ea36795b3b39f7f77de0e8542f996238a4d1e39fb19974e57c"],"comprobar_termux_luna.py":["19d6887c204d01013c99ec964bbd7e02c7b5056627cbc6f8778dadab753b612e","72d56a285ef1afb3690ea3da8f02968783ade17cc10a21de9c36b0c7aa7f73fe","aca10b647d6a639213c7ab2b11ce5c92a48bad97d0930e932bc6329dd0dcd73a","89aab126e92973b5247f4816a9fa5521df142ef70136651eb4e52791fce2f61f"],"instalar_puente_luna8.py":["419e32e5148f241b7a5a740059056a2b57f91dab9cb6074c70c5d0ed153c5d20","c9fc0bab3575c064d6d0e98b42cc4c6e597dd24e17c6d324e7953cf5a2ea093f","98a27cb234cb41f05c11c5823de867242b1b174d1bcee8c1257bad382875e500","f7438a8a887e5a0c099ff99553f0e15289fbe37b856bfb3d6dbf0479cea1df37"],"preparar_puente_android.py":["0b438675bbcd22618786303dcf2f3f14e6e4f45aa2dd9ca24fe7dab503d7b876","0f5b659853c0a48fac7abb6f0efe852b50addc56ca9b16142f6e3d3e1256e749","3bb2a843a1416a68e9b03e78db41fbd0083d06c8f6e846323a4b481027cc17b3","19f88fbe3b16f3a838e4e7f05614b4d99fb4c4dd5316c30255706a6b46fbb769"],"puente_luna.py":["098f1eb703b01a9f7c96d6f315b76e0e7951dff09353e0eef2343b2b710b8df0","d40c41f57c76617a65078f829c8856f35e5efbc1c28fb98eaccddab15a523c7f","3403009f07f8e3a8b643939285d5ecfceb1a737b4190c849f37155aad903dd05","4bcee83db9d76653d2751091441497b595829a6dab19395e9ce0ee1444752bfb"],"test_comprobar_termux_luna.py":["b5944bf6b3a889e47d59a6024cde3c88644d988d40d2f333102fe69da729e782","b56cc35df47e5ccf2f6aad35e3c30a544074d797473a1adc1994c78cc07ecacc","c8f9b95832268c831a68ae1c97f11faa3106f3e7b9c05e19b20c8da3ca2f9c08","1cf2ed814836407221b8fa95121b94a3d941b440b3fa8d442c3d50974451614f"],"test_instalar_puente_luna8.py":["0b53bd1cf4241fd182bbd6cd94764703379e6b541da76540630523cf165868d2","10cbae41835fcfee54d963631c327ad878eccf379737a1f25407deaddb30c545","d4563908535e24e89c3b8149068ca78f73b5ee3e739f3899d491d026d356b5a1","455f8b16cd4cfc6674a7aa1311ac095bc56632c702f6d191ef69e4c9029a0f4e"],"test_luna_oracle_launch.py":["9e66577499b038ea0875951ca72ef7d174423beac62292281fadcb2591654386","93fb5bc34424f9ee163ab6974cabedc0b5c3b57613fba3db8914df169db0a044","ee7f79c581c58611dfb4995a7d93d1112acc1a9983b04bef78a6849a67975b52","36db67b5daed082df981aa1431d27e7895e1303aeca55b91e540900bf779112c"],"test_puente_luna.py":["c464a3dceb04b8bc5bda518f6c1214de7f137c35f4e135e1130f063e22ce326a","b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3","fecfcdd934a72ec89f834d64c95b2b05d28adc97ae736e5830e868593277dcf5","a00ae297cb613d9493a7e76cb58c0d87fc1d4febbaf5cdadb7ec7d43ba3ee59e"],"test_luna_oci_capacity.py":["f039fbf48682ea08ac7ae3f16043a036aac72a89fcafe437b3da2d6c022b9e98","335adc1e6912698871039766d29e20365039a2e1504972064639881a812d039f","2e832018dde4eb983d418d8bc986c5d0df93548c8d6e3b338ef64adf33f216ac","abcfc13948a7f8016ba9a140d5a5fe2d9a6fa71b254e77162548e54eef333a62"],"test_luna_oci_iam.py":["177e53b5ab92ef5cf716b277b7c8ff9ae9c98bb08de4029228759dbf668940f2","b38a187f96202d2287c551f68efa2fbeab7883af6534dfc524a52847c34241bd","d376899c9c8635433ed68a342e75a5bc2f2e4b4d2127be6e02ed5f8e7e98d068","bad24304d517cd0324b736c5a43e8b08b4e5df8635201a936d6bfda4eda70900"],"desplegar_luna_oracle.sh":["80f3d84d139c15b4596f0bb75156e3b1d63c0364ffe67c821e59e773c6a175e9","915965854f7afad0e3248bbf64e3b352b1a54b21974996feea66e1f1d720e75c","05cc134f862dc741d810afb4c3704729e4c54d27fcf6917c1a4b32e100431821","e17b140d862870742540efaeb5db57c8c0f6d51835719ae5b92c48acac22b914","2b370ff1ae09f144e7d785225e9e58a772409301d689d9f3444d3af613794311","6463cf7048f9a7d90b0257291e9ccaa3707ca4d393b758c0a9e26283dfc27aff","b3cb0dc139cb78a0f533818eee0775f288139c5ddfdf3c54460db5a17af32b17","c1517decc90b4a5d34e4a9d9ce7b8db4fb91f6bcd3096c2d89891a4d5fd035bd"],"instalar_servicio_termux.sh":["60fb1d1dfff70378d9ae0a0143c6770abd9347c41252310ef6dd359c8c766b0e","3e090cb3ae547719835723d1b7d9808a4df2c789302414a79ba3de96944fd7fa","0316da4e06a976eab21abd0ec22f5191bea9baa226805d179c424cd6af0879b8","7cee1afda9ca6f4fff9f07d74d7605f780744e75c85db8b5c2e934c2120cb88b","e69a921081b7c496657dd05ac00fee7b3d133e123a926971cdddb371e30640ad","c80b67aec80523da5842dd7259d58ccabfd9a691ce707fdfc6b9a9a783fcdca8","194b56cf54f35fda022f62b3e3c39273c28ed7e0ef78cd38d6c429be9053d3f7","0eb4160a1f081a842689b83e9c361634e44481aee50e7ed60dc32ab4ad0b4c50"]}
PUBLIC_DOCS={"GESTOR_KEYS.md":["85fa413e4c1784d2df48c5b53e1f49e8d3cf95a789d93ead9c72c49daa6a8490","6b46af3191231a18de850b94177a68af6ce217b5a00753dfb0b7292f9e96da2b","5f117645adfbf43a4b3f13279cb01f96569cd06a24ab000740bab562e6b33777","f3c8d9874d436bb018b4d0dc5fd04076dee78a4d70024364011913c03b998c3e"],"README.md":["9aad6b368ab989d50c16ee217186df9fa7b771df44fbc601d2ce6d82f430313b","03c52449cb0ef5f9b4edc25b5977eb44e14a59639f922256dfec7ae7c7b420e3","09a4866f1dcfae3754bb43dac30615c31d61ddbc8508574718d37b9945af166a","d501fddf0c4f09ca7ea0ad45af900230da32a5971593ceca61ab594f3d29381e","a05ec3a9656ffa2f68dd335c9234bd8a266283e898bf0f302f55f87e85cae42f","3a5217d935e5d32a5dfcbb0561c6e4b730a2aba6646b09a47a3d2363b47ed348","85902e550098994ff71471e0583bbaf462efbb75aa808055e2f434e367369262","67ff7dc7dd786f1844c1371f9ec4d6ab9107a34b1203a2c5247b3473dc5d06aa"],"RESUMEN_ARCHIVOS_LUNA.md":["7720090b8cca3a865b756855f6e036c8c92f446ec4fdc109b391a8287ec3f5ec","825a214650b6b655931ec0a6afd87bd1325f69909cac9f59b655ca819fad4b88","738fcb23b386e3e56188b5bbd089311a54b745c9489c69372251a3cebbe89878","db5d4f11b6a812fcbcc99bc0e679f37e087982f93d227c9e1dbe8e0b9eacd7be"],"RESUMEN_LUNA_COMPLETO.md":["fab9e508dec2da3df885fd5d3affb411add007dda9b20068b01356fb9e0299ea","819ef4ecf48f8789cbd2ccbde2a5b7ac49efd1cbc471646aae28e65ca9e64a21","800efae77e3d58f5a9ae2c75cf142d9c2ab2d1f475cefe8f84d71cdbcef4fdbd","550188152d1dc405ec9506ef68b1293bd9ee70b6ec6b9851821fe7ae6a8e166d"],"AVISOS_825.md":["c319d5f9855f5f9887ea0dabaa71ef8265b0c8f510a0969d615c773c223850ae","cfdee1533dc6685759a952a57a281710128912b5826e39d4f73a96250c3f5772","bdb652f9ede7e22f82607ccdb5fc72a98e6bf05c1cf0b148f68d828fe2d54746","7f9c535ca9657d83700f4678aecf86b7c65bae0ce9e28f170d41d9406749872d"],"PRECIOS_822.md":["0c41838bf3179b327de0d61c35406c98bd3ad63e547dbebc55354a450c5a9bb1","532f8eee860bb8649b82e8596429999f3e8b92783cbed1266f510dea33308cc2","57484115aec95424ee6485dc431cbafad5e881f786a807226ca08e975cb8b160","55292b959ad284510766a916e8fd7147ce113d1b45e07d7bc7e94fda8614b9cf"],"REVERSION_CONJUNTA_825.md":["2aef5017267b9482c2e2695ecec3841a7173694d77b557ee3f8a25322a7b416b","17569198d26ec4c4c822f757f4958e4eb5716b7474ad37800e4be4eb4b7aba61","6fb904afbada3a851be4f5749a4e6774ba0ea5c552b6bc010147fc8e36e30c52","6475d7e6baf295b60467631a61fcfa9008caf74256ca1058fc6bbed2790d2551"],"RUNIT_825.md":["80ad0cadebc6f096702bd86f9f0b3b2f3d2e75e8f7ad1f0d208a3319be18afba","15b67b9600e99218fe3db7f0c8847f87ca1012301ce5b44f20abbad736ba2063","95956a1b6a47a2b64dcb3a7b5f3dd3f5342a0543cecaffbc1653c4420c86044f","50bdcdcc81429e7e40a581f65a7b4ffbe0a9674d474ab26fbb4cf8aede7934c5"],"SERVICIOS_825.md":["ea6c89af052192aef531755ee4f4e9c3e0a6085b2578a5ece8607ced3ffcfac7","8703da1f009e50ec33ba132d6d2fb3d690eb38b978ebaf0be5693254907a510f","c409381560daba7deedc0e5dc384f5c8078c9f646542ed8a620eb5a22017e162","13b75ce29a918d25785f70c7766bd5140a993803e366bea9d84020ca87b193e3"],"AGENTS.md":["d6372b16d7fc07f05162deca9b59a0b3709fba98ca332437924339f1dddefb1a","0f129777e065b3648814927ff2737e514a9cb0fa895990032078b695d0bff7c8","708db0a244cc5600a8910c67520e0ebfcdf3f9d168088c3553490cdfae766f2c","41055364b8350f2064766a670b7bdd92c57030f32f4b0ea7ff523ef1f1637b9a","1fb3e1eaff1d2a8b90c2eaca5d0359f4260f3ec5c3b0de93c1209d09aaf585d3","9985e3ce8a822541a60fe2c3e16935e8f63257fa15d2df03d24bebca2621e626","3d2a164a01410f9157900e5e84800f8e93f8aac0d5d743ba754970416e112ec3","0dbdaf8a74e2d21e3fdcee856b67121fa7c03368d99129bb4174ade4c59bfb5c"],"MANTENIMIENTO_LUNA.md":["1d52f0ab288a78070cdb939809212631c75e14ccc224b142201600667b6551a8","ed9ca844d3d2a2db1b543f87ee77144ca7064588e4606e04faf87c5de3f57ddc","ad2c40c96901e72b22b588b96d6b2e67a8d9415e856584a1ce44874694eb3d11","70bf1b621001d842cc3cfa61dbbfbfdba57ce4c4548477fd6e85354d3df161b9"],"ARQUITECTURA.md":["0590d020f944a6af336acd71e7e4e8db4cdd519c7c3ee63e6f309de1ecbf46d9","2d069ffb56a3f316159b07390cee7b761ac7e632b53cd87f1b30944a2573274c","8168336b96cf65f1ab7fdc07c11f5a51122d4be8705ad4a7ec3d05d106b0658f","8311b6ca884562a0a03fbca05b4a398d2dc79396b8089848164c49f8bc5c0f72"],"HISTORIAL_ANDROID.md":["9e6fb9e420a10fca54cc10a5194005a9a32eeb79d83f54f17ef2ca2a244ff8ad","5cf908d8c87e152a4ec8286725116822927a39e5995d0377612c7ac5e1d7bc68","b56f96983b8bdced5026d84db2ed898436ad0357a7bdb9c4db10ba43bb79bac5","06e8b54e1102e45d5a91a900b4ee83cde664983e148579ab7205e17b4d1b1c33"],"README-transition.md":["0ab1547f3414b66250c5b0a101ceec623e00b0f5834eef5d155017490eef9fc8","10ec14e32c53e1e212f8348032e83ffb776e3211f0115dbc8b7dc50fe57cd663","2479a4adfbe2f7e2450baf90fc40c8643907c16bf079bf8d4daf135ee8a44ed0","5bb04bc7466e1a76eee532ea07b8e54a2d7c732543b16934788ef107fa98b790"],"CANAL_837.md":["56740f444b82987d5945e3fc49897ddf2009cd3afbdb908ad72519cdf8e24511","5fc11959445449f07fb058528529f8929c8771c235f2f86cc141af91e1624db5","cccecdc551489ca8d09b71efd30e89b046bcea49c2d18a0764f8a8d727e757fa","6921e40f936a38baa4287df65c552b660626478d8a42bcec0d53f09f491ff249"],"SERVICIOS_834.md":["7cdb716c2d144fe465cd0cb1a2826a6d6ce2e9d141ca22b3231f13d1800d6f5b","c8d3244c2a51cc57a64056f5b43c52412cabf65b719b3a831c1080d400a844cb","f08c1284251839834491e8f1cb16ef75279da79e65f47de8237aaa5478cd33fa","7f169d773a5fe076ad9ee9ac36ad8e695981567bcfb29100bba0e5553cdcd925"]}
PACKAGE=a.DELTA_PIN
JOURNALS=(g.JOURNAL,".luna_transaccion_actualizacion.json",".luna_manual_lifecycle_qa.json")
EXCLUDED=frozenset("build dist node_modules cache log logs resultados target tmp vendor __pycache__".split())
CODE_TYPES=frozenset((".py",".sh",".js",".html",".css"))
OTHER_TYPES=frozenset((".md",))
SHADOW_SUFFIXES=(".pyc",".pyo",".so",".pyd",".dylib",".dll")
PREFIX=Path("/data/data/com.termux/files/usr")
ACTUAL_ROOT=PREFIX.parent/"home"/"luna"
class Hold(RuntimeError):
    """Only predefined categorical public reasons; no path/digest disclosure."""
    pass

def stop(reason):
    raise Hold(reason)

def present(fd,name):
    try:return os.stat(name,dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError:return None

def runtime_header(path,*,proc=False):
    flags=os.O_RDONLY|os.O_NONBLOCK
    if not proc:flags|=os.O_NOFOLLOW
    fd=os.open(path,flags)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):stop("HELD_RUNTIME_ELF")
        hdr=f.read(64);after=os.fstat(f.fileno())
        if g.ident(st)!=g.ident(after) or len(hdr)!=64 or hdr[:4]!=b"\x7fELF" or hdr[4:7]!=b"\x02\x01\x01":stop("HELD_RUNTIME_ELF")
        if not proc and g.ident(Path(path).lstat())!=g.ident(st):stop("HELD_RUNTIME_ELF")
    machine=int.from_bytes(hdr[18:20],"little")
    if machine not in (62,183):stop("HELD_RUNTIME_ABI")
    return machine,g.ident(st)

def runtime(root,binary,mode):
    if not sys.flags.isolated or not sys.dont_write_bytecode:stop("HELD_RUNTIME_ISOLATION")
    exe=Path(sys.executable).resolve(strict=True)
    pm,pi=runtime_header("/proc/self/exe",proc=True);em,ei=runtime_header(exe)
    binary=Path(binary)
    if not binary.is_absolute() or binary.is_symlink() or binary.resolve(strict=True)!=binary:stop("HELD_RUNTIME_BINARY")
    tm,ti=runtime_header(binary)
    if (pm,pi)!=(em,ei) or tm!=pm:stop("HELD_RUNTIME_ABI")
    page=os.sysconf("SC_PAGE_SIZE")
    if page!=4096:stop("HELD_RUNTIME_PAGE")
    v=tuple(sys.version_info[:3])
    if mode=="TERMUX_EVAL":
        if Path(root).resolve(strict=True)!=ACTUAL_ROOT or not exe.is_relative_to(PREFIX/"bin") or binary!=PREFIX/"bin"/"tesseract" or os.getuid()<10000 or pm!=183 or v[:2]!=(3,14):
            stop("HELD_RUNTIME_TERMUX")
        p=subprocess.run(["/system/bin/getprop","ro.build.version.sdk"],capture_output=True,timeout=5,env={"PATH":"/system/bin"})
        if p.returncode or p.stdout.strip()!=b"35":stop("HELD_RUNTIME_ANDROID")
        api=35
    elif mode=="HOST_QA":
        if Path(root).resolve(strict=True).is_relative_to(PREFIX.parent) or pm!=62 or sys.platform!="linux":stop("HELD_HOST_QA")
        api=0
    else:stop("HELD_RUNTIME_MODE")
    return {"mode":mode,"machine":pm,"page":page,"python":v,"api":api,"python_id":pi,"ocr_binary_id":ti}

def shadow_guard(rootfd,old,new):
    names=a.names(rootfd)
    if any(n in names for n in JOURNALS) or ".luna_adaptive_code_HELD_QA" in names:stop("HELD_PENDING_TRANSACTION")
    if (set(new)-set(old)) & names:stop("HELD_DESTINATION_COLLISION")
    forbidden={n.lower() for n in sys.stdlib_module_names}|a.DEPS|{Path(n).stem.lower() for n in new}|{"conftest","sitecustomize","usercustomize"}
    for n in sorted(names):
        lower=n.lower()
        if lower.endswith(SHADOW_SUFFIXES):stop("HELD_IMPORT_SHADOW")
        st=present(rootfd,n)
        if st is None:stop("HELD_ROOT_CHANGED")
        if lower in forbidden and (stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode)):stop("HELD_IMPORT_SHADOW")
        # No recursion across private live data. Metadata-only check for a
        # top-level importable package marker, with NOFOLLOW.
        if not n.startswith(".") and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) and stat.S_ISDIR(st.st_mode):
            d=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=rootfd)
            try:
                if g.ident(os.fstat(d))!=g.ident(st):stop("HELD_ROOT_CHANGED")
                if present(d,"__init__.py") is not None or present(d,"__init__.pyc") is not None:stop("HELD_IMPORT_SHADOW")
                if g.ident(os.fstat(d))!=g.ident(st) or g.ident(os.stat(n,dir_fd=rootfd,follow_symlinks=False))!=g.ident(st):stop("HELD_ROOT_CHANGED")
            finally:os.close(d)
    if a.names(rootfd)!=names:stop("HELD_ROOT_CHANGED")

def select_extras(rootfd,old,new):
    shadow_guard(rootfd,old,new)
    current=a.code_names(rootfd)
    if not set(old)<=current:stop("HELD_BASE_MISSING")
    e=current-set(old)
    if e & set(new):stop("HELD_DESTINATION_COLLISION")
    if not e<=set(EXTRAS):stop("HELD_UNKNOWN_EXTRA")
    # Read only exact publicly reviewed names after categorical gate; no
    # paths/hashes of unknown extras or fixture sentinels are read or emitted.
    if not all(a.safe_extra(n) for n in e):stop("HELD_IMPORT_SHADOW")
    selected={};budget=[0]
    for n in sorted(e):
        b,_=a.read(rootfd,n,budget);h=a.sha(b)
        if h not in EXTRAS[n]:stop("HELD_EXTRA_PUBLIC_HASH")
        selected[n]=h
    return selected

def approved_private_basename(name,h,old,new):
    # A private-looking basename is readable only if the manifest hash is
    # independently pinned public code. Never allow private directories.
    return h in ({old.get(name),new.get(name)}|set(VARIANTS.get(name,()))|set(EXTRAS.get(name,()))|set(PUBLIC_DOCS.get(name,())))

def safe_legacy_relative(rel,h,old,new):
    if not g.safe_relative(rel):return False
    parts=rel.split("/")
    if len(parts)>12 or any(p.startswith(".") or p.lower() in EXCLUDED or a.PRIVATE.search(p) for p in parts[:-1]):return False
    n=parts[-1]
    if n.startswith(".") or n.lower() in EXCLUDED:return False
    suffix=Path(n).suffix.lower()
    if suffix in OTHER_TYPES:
        # Legacy documentation may contain personal information: read only
        # exact known public bytes as established by its manifest hash.
        return h in PUBLIC_DOCS.get(n,())
    if suffix not in CODE_TYPES:return False
    if a.PRIVATE.search(n) and not approved_private_basename(n,h,old,new):return False
    return True

def read_manifest_checked(fd,old,new):
    raw,mode,ident=g.read_at(fd,"manifest.json",g.MAX_MANIFEST)
    m=g.parse_manifest(raw)
    if any(not safe_legacy_relative(n,h,old,new) for n,h in m["files"].items()):
        # HOLD before opening any member, including private-looking code.
        stop("HELD_LEGACY_UNSUPPORTED_PATH")
    return raw,mode,ident,m

def checked_tree(rootfd,name,old,new,*,active=False):
    """Exact recursive old seal with prevalidated privacy policy, no
    unlisted files or directories, same g.tree_snapshot receipt structure.
    Manifest is prevalidated BEFORE first code read, no re-read gap.
    """
    s=present(rootfd,name)
    if s is None:
        if active:stop("HELD_ACTIVE_SEAL_MISSING")
        return None,{}
    g.owner_dir(s)
    fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=rootfd)
    dirs={};files={};total=0
    try:
        if g.ident(os.fstat(fd))!=g.ident(s):stop("HELD_LEGACY_CHANGED")
        raw,mode,mi,m=read_manifest_checked(fd,old,new)
        if active and m["version"]!="8.0.43":stop("HELD_ACTIVE_VERSION")
        files["manifest.json"]=g.entry(raw,mode)
        expected_dirs={n.rsplit("/",1)[0] for n in m["files"] if "/" in n}
        expected_dirs|={q for d in tuple(expected_dirs) for q in ("/".join(d.split("/")[:i]) for i in range(1,len(d.split("/"))))}
        if len(expected_dirs)>g.MAX_ENTRIES:stop("HELD_LEGACY_BOUND")
        def walk(h,prefix=""):
            nonlocal total
            names=os.listdir(h)
            if len(names)>g.MAX_ENTRIES+1 or len(names)!=len(set(names)):stop("HELD_LEGACY_BOUND")
            for n in sorted(names):
                rel=prefix+n
                if rel=="manifest.json":continue
                q=present(h,n)
                if q is None:stop("HELD_LEGACY_CHANGED")
                if stat.S_ISDIR(q.st_mode):
                    if rel not in expected_dirs:stop("HELD_LEGACY_UNLISTED")
                    g.owner_dir(q);child=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=h)
                    try:
                        if g.ident(os.fstat(child))!=g.ident(q):stop("HELD_LEGACY_CHANGED")
                        dirs[rel]=stat.S_IMODE(q.st_mode);walk(child,rel+"/")
                        if g.ident(os.fstat(child))!=g.ident(q) or g.ident(os.stat(n,dir_fd=h,follow_symlinks=False))!=g.ident(q):stop("HELD_LEGACY_CHANGED")
                    finally:os.close(child)
                else:
                    # Reject unlisted descendants BEFORE opening them.
                    if rel not in m["files"]:stop("HELD_LEGACY_UNLISTED")
                    b,mode,_=g.read_at(h,n,g.MAX_FILE);total+=len(b)
                    if total>g.MAX_TREE or g.sha(b)!=m["files"][rel]:stop("HELD_LEGACY_DIGEST")
                    files[rel]=g.entry(b,mode)
            if set(os.listdir(h))!=set(names):stop("HELD_LEGACY_CHANGED")
        walk(fd)
        if set(files)!=set(m["files"])|{"manifest.json"} or set(dirs)!=expected_dirs:stop("HELD_LEGACY_INCOMPLETE")
        raw2,mode2,mi2=g.read_at(fd,"manifest.json",g.MAX_MANIFEST)
        if (raw2,mode2,g.ident(mi2))!=(raw,mode,g.ident(mi)) or g.ident(os.fstat(fd))!=g.ident(s) or g.ident(os.stat(name,dir_fd=rootfd,follow_symlinks=False))!=g.ident(s):stop("HELD_LEGACY_CHANGED")
        return {"version":m["version"],"root_mode":stat.S_IMODE(s.st_mode),"dirs":dirs,"files":files},m["files"]
    finally:os.close(fd)

def live_entry(rootfd,rel):
    parts=rel.split("/");opened=[];parent=rootfd
    try:
        for n in parts[:-1]:
            s=os.stat(n,dir_fd=parent,follow_symlinks=False);g.owner_dir(s)
            d=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
            opened.append((parent,n,s,d));parent=d
            if g.ident(os.fstat(d))!=g.ident(s):stop("HELD_LIVE_NESTED_CHANGED")
        b,mode,ident=g.read_at(parent,parts[-1],g.MAX_FILE)
        for p,n,s,d in reversed(opened):
            if g.ident(os.fstat(d))!=g.ident(s) or g.ident(os.stat(n,dir_fd=p,follow_symlinks=False))!=g.ident(s):stop("HELD_LIVE_NESTED_CHANGED")
        return g.entry(b,mode),g.ident(ident)
    finally:
        for _,_,_,d in reversed(opened):os.close(d)

def seals_and_live(rootfd,old,new,base):
    active,listed=checked_tree(rootfd,g.SEALS[0],old,new,active=True)
    previous,_=checked_tree(rootfd,g.SEALS[1],old,new)
    seen={};total=0
    for rel,h in sorted(listed.items()):
        # Only exact manifest-listed safe code/docs; no broad live recursive
        # traversal. Legacy live nested entries remain in place, not managed.
        entry,ident=live_entry(rootfd,rel);total+=entry["size"]
        if total>g.MAX_TREE or entry["sha256"]!=h or entry!=active["files"][rel]:stop("HELD_LIVE_SEAL_MISMATCH")
        seen[rel]=(entry,ident)
    # Every current top code file must be included exactly in active seal.
    for n,h in dict(base.full_top).items():
        if n not in seen or seen[n][0]["sha256"]!=h:stop("HELD_LIVE_SEAL_MISMATCH")
    return {g.SEALS[0]:active,g.SEALS[1]:previous},seen

@dataclass(frozen=True)
class Descriptor:
    # Private in-memory only, never serialize to a public response.
    package:str
    root_identity:tuple
    lock_identity:tuple
    base:a.BaseReceipt
    stage:a.StageReceipt
    old_seals:dict
    listed_live:dict
    runtime:dict
    pin:str=""
    @property
    def transaction_input(self):
        return {"managed_actual_old":dict(self.stage.managed_old),"managed_new":dict(self.stage.managed_new),"preserved_top":dict(self.stage.preserved_top)}
    def public_category(self):
        return "EVAL_PREPARADO_NO_INSTALADO"  # not release eligibility

def descriptor_pin(receipt):
    obj=asdict(receipt);obj.pop("pin")
    return g.sha(g.json_bytes(obj))

def context(root,stage,token):
    root,stage=Path(root),Path(stage)
    g.require_locks(root,token)
    rp=root.resolve(strict=True);sp=stage.resolve(strict=True)
    if rp!=root or sp!=stage or rp==sp or rp in sp.parents or sp in rp.parents:stop("HELD_STAGE_LOCATION")
    s=stage.lstat()
    if not a.owned_dir(s) or stat.S_IMODE(s.st_mode)!=0o700:stop("HELD_STAGE_LOCATION")
    rs=os.fstat(token["fd"]);root_id=(rs.st_dev,rs.st_ino,rs.st_uid,rs.st_mode)
    lock_ids=tuple((n,g.ident(os.fstat(f))) for n,f in token["locks"])
    return root_id,lock_ids

def stage_exact(stage,receipt):
    got=g.top_snapshot(stage)
    if {n:x["sha256"] for n,x in got.items()}!=dict(receipt.managed_new) or any(x["mode"]!=0o600 for x in got.values()) or set(os.listdir(stage))!=set(dict(receipt.managed_new)):stop("HELD_STAGE_CHANGED")

def map_runtime(root,stage,binary,model,mode,receipt):
    root=Path(root).resolve(strict=True)
    for k in ("HOME","TMPDIR"):
        value=os.environ.get(k)
        if not value:stop("HELD_RUNTIME_ISOLATION")
        p=Path(value)
        if p.resolve(strict=True)!=p or p==root or root in p.parents or (p in root.parents and not (mode=="HOST_QA" and k=="TMPDIR")) or not a.owned_dir(p.lstat()) or stat.S_IMODE(p.lstat().st_mode)!=0o700:stop("HELD_RUNTIME_ISOLATION")
    if Path(tempfile.gettempdir()).resolve(strict=True)!=Path(os.environ["TMPDIR"]):stop("HELD_RUNTIME_ISOLATION")
    facts=runtime(root,binary,mode)
    result=o.run(stage,model,binary,dict(receipt.managed_new))
    if any(result.get(k)!="PASS" for k in ("AUTO3","LINE7","FALLBACK11","ENG_PIN","UNIFORM_NO_OCR")):stop("HELD_OCR_RUNTIME")
    facts["ocr"]=result
    if runtime(root,binary,mode)!={k:v for k,v in facts.items() if k!="ocr"}:stop("HELD_RUNTIME_CHANGED")
    return facts

def evaluate(root,stage,raw_maps,raw_delta,model,binary,mode,token,*,checkpoint=None):
    """No mutation of live Luna. Temporary stage private outside root only.
    All actual phone results remain local. No production/install CLI.
    """
    if checkpoint is not None and mode!="HOST_QA":stop("HELD_TEST_CALLBACK")
    ck=checkpoint or (lambda _:None)
    captured=False
    try:
        rid,lids=context(root,stage,token)
        old,new,_,_=a.maps_and_delta(raw_maps,raw_delta)
        rootfd=token["fd"]
        selected=select_extras(rootfd,old,new)
        base=a.collect_under_lock(rootfd,old,new,VARIANTS,selected)
        captured=True
        old_seals,listed=seals_and_live(rootfd,old,new,base);ck("base_captured")
        sfd=a.safe_open_dir(stage)
        try:sr=a.build_managed_stage(rootfd,sfd,base,raw_maps,raw_delta,VARIANTS,selected)
        finally:os.close(sfd)
        facts=map_runtime(root,stage,binary,model,mode,sr);ck("ocr_checked")
        # Fresh full receipt under the same authenticated locks.
        shadow_guard(rootfd,old,new)
        a.verify_receipt(rootfd,base,old,new,VARIANTS,selected)
        sealed2,listed2=seals_and_live(rootfd,old,new,base)
        if (sealed2,listed2)!=(old_seals,listed) or context(root,stage,token)!=(rid,lids):stop("HELD_RECEIPT_CHANGED")
        stage_exact(stage,sr)
        r=Descriptor(PACKAGE,rid,lids,base,sr,old_seals,listed,facts)
        return replace(r,pin=descriptor_pin(r))
    except Hold:raise
    except a.Held as e:
        if captured and str(e) in {"PUBLICO_DISTINTO","EXTRA_PUBLICO_DISTINTO","BASE_CAMBIO","FUENTE_CAMBIO","FALTAN_FUENTES_PUBLICAS","COLISION_DESTINO","EXTRAS_NO_APROBADOS","FUENTE_NO_VALIDA","FUENTE_NO_LEIDA"}:stop("HELD_RECEIPT_CHANGED")
        # Stage helper emits only categorical constants, not raw paths.
        categories={"PUBLICO_DISTINTO":"HELD_BASE_PUBLIC_HASH","VARIANTE_NO_EQUIVALENTE":"HELD_BASE_SEMANTIC","BASE_CAMBIO":"HELD_RECEIPT_CHANGED","FUENTE_CAMBIO":"HELD_RECEIPT_CHANGED","FUENTE_NO_VALIDA":"HELD_SOURCE_PERMISSION","FUENTE_NO_LEIDA":"HELD_SOURCE_PERMISSION","EXTRA_PUBLICO_DISTINTO":"HELD_EXTRA_PUBLIC_HASH","COLISION_DESTINO":"HELD_DESTINATION_COLLISION","EXTRAS_NO_APROBADOS":"HELD_UNKNOWN_EXTRA"}
        stop(categories.get(str(e),"HELD_SOURCE_MAP"))
    except o.Held:stop("HELD_OCR_RUNTIME")
    except SyntaxError:stop("HELD_STAGE_SOURCE")
    except (g.Held,OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError,subprocess.SubprocessError):stop("HELD_LOCAL_VERIFICATION")

def revalidate(root,stage,raw_maps,raw_delta,model,binary,mode,token,receipt):
    """Fresh lock boundary prior to any separately confirmed transaction.
    Recheck source, modes, exact sealed recursive tree and actual OCR again.
    Never authorizes write, service stop, journal or update by itself.
    """
    try:
        if type(receipt) is not Descriptor or receipt.package!=PACKAGE or receipt.pin!=descriptor_pin(receipt):stop("HELD_RECEIPT")
        if context(root,stage,token)!=(receipt.root_identity,receipt.lock_identity):stop("HELD_RECEIPT_CHANGED")
        old,new,_,_=a.maps_and_delta(raw_maps,raw_delta)
        rootfd=token["fd"];selected=select_extras(rootfd,old,new)
        if selected!=dict(receipt.base.preserved_top):stop("HELD_RECEIPT_CHANGED")
        a.verify_receipt(rootfd,receipt.base,old,new,VARIANTS,selected)
        sealed,listed=seals_and_live(rootfd,old,new,receipt.base)
        if (sealed,listed)!=(receipt.old_seals,receipt.listed_live):stop("HELD_RECEIPT_CHANGED")
        stage_exact(stage,receipt.stage)
        facts=map_runtime(root,stage,binary,model,mode,receipt.stage)
        if facts!=receipt.runtime:stop("HELD_RUNTIME_CHANGED")
        shadow_guard(rootfd,old,new)
        a.verify_receipt(rootfd,receipt.base,old,new,VARIANTS,selected)
        if seals_and_live(rootfd,old,new,receipt.base)!=(sealed,listed) or context(root,stage,token)!=(receipt.root_identity,receipt.lock_identity):stop("HELD_RECEIPT_CHANGED")
        stage_exact(stage,receipt.stage)
        return True
    except Hold:raise
    except (a.Held,g.Held,o.Held,OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError,subprocess.SubprocessError):stop("HELD_REVALIDATION")

if __name__=="__main__":
    print("HELD_EVAL_ONLY_NO_INSTALLER");raise SystemExit(2)
