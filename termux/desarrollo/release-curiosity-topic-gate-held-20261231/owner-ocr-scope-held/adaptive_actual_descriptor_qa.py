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
    if not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:stop("HELD_RUNTIME_ISOLATION")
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

# Exact public archive of .42, independently SHA-verified at assembly.
# This catalog is for previous-seal paths only; never admits active old code.
PREVIOUS_42 = {'automejora_luna.py': 'cbca98e5de3d5b0fa74954d4b92ede5e11f712bbd8eefa7ded8dd34bdf265084', 'gestor_keys_luna.py': '4f963ec4a26504ffdb0fe39a91669627a1bedcd147c96e2823a0ace200d7d4ee', 'inventario_luna.py': 'f8a844246be5862a7ae8cf6852dbac9eb4d68945d44982be7e156defe1c7edb8', 'luna.py': '904589b6085d8bb86e07e04e25b51bfb9a8e2bf0b4509a088e163f75cc800d2c', 'luna_actualizador_motor.py': '2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e', 'luna_agente.py': 'ad264a196bc9b013cad7eefa0182630a2b4a4b0cdc116d1be1c9b5323f2860e1', 'luna_aprendizaje.py': 'a9a975400d7027df52eb37abf3727d88b114bed4221a756b30df465d0cad5428', 'luna_auditoria_capacidades.py': '11bb0cfca53ffacf354c39d37b453d2674b0614a7c2794c6d8bcc25d2413fbb2', 'luna_auto_updater.py': '1a9a0c0f99f2d8739903ad43edd1668328b8bc57aa19e2a7f80ae724e523c18d', 'luna_autoconfiguracion.py': '5c0c93d544e9704357720794e4801985ed973a2c11c8ef5b77bb123861b35024', 'luna_canal_entrega.py': '000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31', 'luna_cerebro_local.py': '6a312bb3364530cecaa0a7351e1fd7bef69afae35307712ed9fd396041b73c7d', 'luna_ciclos.py': '40848cb93296df18eccb18c0f10cb27581dacaaaddbb1fc3a123a08dbd46ff23', 'luna_cognicion.py': '7918aee60a08ef5bca5c0c729c73cbdb35b09096a5f970e251b97b3d20a2e502', 'luna_conocimiento.py': '9ac95ae13fadf8b71bf0c49a500ee2835608873c00086f5bf5e4f4b638f964a1', 'luna_continuacion.py': '5c5e150aba67a6a5275a931c56671166f0e4a913cc5187e86684e02725363d90', 'luna_control.py': '53282cfb291a81972b3e0fc881fd7f14c3eb735a41de9c5b68b807f3ca9763d9', 'luna_curiosidad.py': 'f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9', 'luna_decisiones.py': '943466ef52b24766bda17bb24365a048b277108c4281a0c065e1ca8bc13c79a2', 'luna_divisas.py': 'edf40230cb4681e19889a2f8d330ce670707a6bd4057c047ed35a9d8e5512a0d', 'luna_experiencia.py': '60cc8d521d1a464945b6fdc3b6497e4e5dab70848a61f0bd541672e6a9e5c12f', 'luna_herramientas_v10.py': '2221ae27c8692646b093d0e37084c0b9e2f5d903b5fdd2d441c5673bd9753c3c', 'luna_ideas.py': '07af1c0881a219ee2be3e7f476c84a5d1dfcc77e06ef4a47333be5c34708d6dd', 'luna_integracion.py': '1d87113f3eb59edf40928262f116b9c1dede9926250553493f2a60c9a5245ab5', 'luna_master_system.py': '1d51dd775ee16d1460fa4bc812f11f8ecc2b79f437594601bc07d4b463bbae97', 'luna_mejora_continua.py': 'bec92af46b8d2ca485592d1a211d8a7569f3edad69a05a46f9922928c6dd37f4', 'luna_metacognicion.py': '3c58637750e0d48c4cbf8c85cff1c72eaad7a5d84fb6152b08143b3bd287cc9a', 'luna_navegacion.py': '45fb76a8c8f21edfb39a9ee221e18c4d92f0e86f93ed9c9489fe9de3e4c17aeb', 'luna_objetivos.py': 'd447da58056c74ec12d4c99c10535475c9de7b3f657be56fdba23aa2dc5f5b3c', 'luna_ocr.py': '2a7cb8330d674007b8847f319fbedbcb0a872e28fb9f56e6d97d1736de32d2a7', 'luna_optimizacion.py': '4db8ba0d8818deab0849e97cb6c96416f18c78780aec68f33ff27d79b81510d0', 'luna_prediccion.py': 'c8a54724e487cb2fead4ea939101ad3c12492f62175374322112fcd68d8b407b', 'luna_recursos.py': 'f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9', 'luna_relaciones.py': '7b9e0d2c6bc1fac97cd90f173c3018de412a16be28bafcec01b8246219e1966c', 'luna_reparacion_segura.py': '245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1', 'luna_reparador_integral.py': '3a0798cc793d94fe875fa8a3726c9d4505576c87df74a464bf7e4b80c2bdd365', 'luna_resolver.py': '03f27d893383c6bcbdac5e40876007a0b29b64ac34509073e2435ba2baaa1d35', 'luna_semantica.py': 'f8f2a5547944542be17164c9ac9de69c95fb1dc7083ad67ab042bbf0b2818074', 'luna_sistema.py': '0c938136d2c0e1d7cb49a70a3854ccff44aedbccc031e0e00e5078e65ad213ea', 'luna_soluciones.py': 'c887962d7e8f99049e69660446410d2a4fc35de1c1a9f67c24cefc29effdd6ae', 'luna_texto_web.py': 'f5dc6576de027dc50fecf4f8d42f5f5b1d7ed727049b9b4a7a91e9f2d6db94b6', 'luna_verificador.py': '9e958ecb70ff610b3628425727f7adadf583b251da2776e96f14491282fea9e6', 'luna_web_avanzada.py': '8f98eb1e1417deb524c6fb416304787229959bdf9bf1ccdf1486f406ebe8825f', 'luna_web_real.py': 'dedb2bbf80a2ef8d660d9495a2201f3ac72547f3d10e987d92506ace3bb040f3', 'memoria_avanzada_luna.py': 'afd88312e82df0d29af44461ff9df31f31d8fd791f2e5f8d4d62b144e6abfea2', 'nube_luna.py': 'feb1d0ac28b6e6d490dc61c16199a51cb1863c31ca189da925faab97d7db2f1d', 'poliglota_luna.py': '2618d5c8910da4077aefd51608f316e1c0293355f5ec3df7a05e951be8602a82', 'sabiduria_luna.py': 'd5764ca02a11066ffff7a24ed112c2058129fd5d569affc9657da8bdfc46c374', 'telegram_luna.py': 'f06b8250345da36b88aa23ff44d191a34e6eec142617cf74f09c05a042b73e8d', 'test_automejora_luna.py': 'b9206cda6139f11c718bb3a5c7162593d28ff6eb18ab70856992e565ba4c8a00', 'test_gestor_keys_luna.py': 'fb648a9cd46ba66625464040e7675af00a1f4fa3723e0da1ea5aefa0ed836949', 'test_inventario_luna.py': '0706e10d034f5d0a3bd45d3aeba12c81188963b9ba0133886ee379df1b276c3f', 'test_luna_agente.py': 'b84fd58f9ea656a4e8bb76909068c6b5929ed885ce52102874f43957befe8c82', 'test_luna_aprendizaje_804.py': 'c5094110d62003e73c986e70e1ca74bbd69b826d0f23f361ea590c12fc8d9c01', 'test_luna_aprendizaje_814.py': '9b73a555420c1da2ccc8af76ebf6cd37201510d46402deb2ac0cf0fe4dbbdcaf', 'test_luna_auditoria_838.py': '46cc1040a75abf62815bdf8e7b46e9c377ec7116423e02559c8e905d91cff346', 'test_luna_autoconfiguracion_842.py': 'db4dddbaf5ad29b9dc6b5849e72f9977b20fe272703938b665f6c8c23e394244', 'test_luna_busqueda.py': '91ffee72fde8e54ed73dd4303d60f42aadf72c1da1948e8fbb023d0b8d24f2e6', 'test_luna_busqueda_835.py': '8d06134b9c20151cb137af4bab0e604c33f7af6efb19e099ee7b4fc425e379f5', 'test_luna_canal_836.py': '9a2c535661e2fa6c5bc3c1c5da435a67c505c51d72b6ef4934b4d421ad7dd571', 'test_luna_canal_control_837.py': '86e6e7a589bd06d2535cd2c53bcd73425c29225234f9c2e2a27acebc1702c79c', 'test_luna_cerebro_808.py': '0e8868f0ee3440cb46a2d5efa10e4f807f84de7377ee143b045429bd063f0914', 'test_luna_ciclos_816.py': '14a5f88161fe6748172a70d665c7cdac222d0c21ccbab44ef0168ba36787f25c', 'test_luna_cognicion_813.py': 'cc6b849de92a32c4c89323b72b33833caa6608b26655f6a8913484e8c1d9996b', 'test_luna_comprension_web_833.py': '5fafa7f01786635eca665a423127fa8bd509650d5b3fdd2caf96257913c19eaa', 'test_luna_conocimiento_834.py': 'ae760716a109fc53e99bd36dcb07120c6028e5046e84e9eff8b9f7019d001aa7', 'test_luna_continuacion_818.py': 'ad1074e9bcdcdaed56607dfa54d5f554abc1eb3efde1974a38f2a6e436e50903', 'test_luna_control.py': '9fc5041d09f9455a939340867c6cdbf3ba3d08eb2010cfe71ec0e8be97a0fee9', 'test_luna_curiosidad_820.py': '114d5a68c222433a5aafbae5c318cb6927835ee5f2cbf6845a2334ee5b1ff8cb', 'test_luna_decisiones_817.py': 'e22369890226ed58d0975ed440ea42deb9f4affb7a49ec4c0f95c0b11818d7b1', 'test_luna_eco_811.py': 'a4440f51dd17a3a1ea957079757a4b58ca9f6496a53a032311be5bd856e5164d', 'test_luna_experiencia_815.py': '5e5859a4e55302a6a5a22696ee5e520e874cdbd72b625e5e88c9f53a6235ae47', 'test_luna_formato_829.py': '6937754a12d64fcae1a589a93f20ff06c9847421cfe0cd055e50af9eb85db540', 'test_luna_fotos_802.py': '413730381976a6d7811672758694408767013a28f7e7d4b9f2e660794d146221', 'test_luna_ideas_823.py': '321fd5a496f0c3c539d0c146ab13b4bf6466c8d317a8945a379b68e8c9045243', 'test_luna_identidad.py': 'ca0dea96f69ee4530c684330d63141407c7294f5bc08721544a1c0ef2bef568e', 'test_luna_integracion_801.py': '45b80115a60f67c599f678cfb1ba45bcc6f93152eb32cd5a318ba898edd7890a', 'test_luna_integracion_825.py': '0ddf3e2b2f826e44bebe675fd8642ee0b429c3aff863fd9236687e32965b608c', 'test_luna_mejora_839.py': 'd9d919e13ea29adda5840c75b6abe38433c8bbe3c8a3c37f66ea873972e6abbb', 'test_luna_metacognicion_819.py': 'ccbe504bff9dc4a04da60930872b7979ee7371bd4c1dc385da0687acbe71f846', 'test_luna_modelos_809.py': '2f842ea8e299b13a324b64f1e73c8c72edaaabd4e5785b6d3ec5c58fcdedff38', 'test_luna_navegacion_807.py': 'b0c13a41795549e0afebf382ebd91841a179f3a0313c96c9697691cf220683a3', 'test_luna_objetivos_821.py': 'b781e3abbadffe85a5cfd871d18f879c57b662ea2fbefcd961745ece015af01a', 'test_luna_ocr.py': '5931a82b7596f019cee48e9e7a46d64c73324e23c20a4ca2eb3b5d771d9d1b13', 'test_luna_ocr_840.py': 'f012caac233ab2d37c36899bc64a777e0aa60d9c32a74890589a04f85cad05d5', 'test_luna_ocr_841.py': 'c78b9cd677e45d135754ef119b11a269508109c914263603a09e4d06515cb79d', 'test_luna_optimizacion_827.py': 'fc95a8907bfd263609300da2af6f4403c1122509d5469d9f62d971b3e0f9bf22', 'test_luna_prediccion_830.py': '1bff7e39e173610ddf9586a4f5ad6a9d5fa937506a063b18b6b676214ad4e5f9', 'test_luna_razonar_803.py': '70c32579905fd078ead380f314e5ade129543290cdd38736bda98d37cb4cfa02', 'test_luna_recursos_812.py': 'c94cdb8b6d198824948076dbbdda96620be8ca64e0b04ab12dddb5696bd7b791', 'test_luna_relaciones_828.py': 'a5e2e4683eb79cff22ed172b5cd829fd44a4ae6eee7fea68de5b2710d2b80696', 'test_luna_rendimiento_810.py': '8e62e6fbd1a98ff924f29345f9e85efbb43c4a46c45273290fe40fdedeb4c3a4', 'test_luna_reparacion_826.py': '8af22301eb913b1bfd12fcd7755ee1f0f46efdc6332cf084e42ea5d6147c4708', 'test_luna_resolver_822.py': '4c8b962d5c60a4381fd1398e773ce6b04b6f31a6c26d052c195957410aed15aa', 'test_luna_respuesta_806.py': 'baeac3cb0dc9735d9ecd01adc323d139d44c4f37935e3eaf310f98276bf94922', 'test_luna_semantica_824.py': 'a405bd6b9e8f69f216ba88e4297b45273aaa077b57f5331cc7066c7761777964', 'test_luna_sistema.py': '71129f6dd05fd7066cf5bf86306674fb75499faaa7d5d3a5784d4901cd6e2265', 'test_luna_soluciones_831.py': '26cbdc39492cbf7c7da2c12d84516f636b4df358b77efdcb92951f960e26e0fb', 'test_luna_v10.py': '7df14cc1773f7f1c930bf6ec1814795a3c10bf380286c3cf9f7d9083c829775e', 'test_luna_verificador_805.py': 'cba3c7a9e4a38b4186f1cdb6721a549ac2706560b7d0e87bfd550b22628c3366', 'test_luna_web_avanzada_832.py': '15b8b468f3746339f1aefaf86ca320f6b7154ef96d45a0dbadd8655bd8a86de9', 'test_luna_web_real.py': '7bc71d9e82bfdb5008c149b5143a8161977c83dc9a5dc5aedc0cf0c4e5f4999b', 'test_memoria_avanzada_luna.py': '1a216d439d72e2f8d27c188d57b26547a970228226f991db8cb49c3e790a02c0', 'test_nube_luna.py': '5ab78a4e82266095bf7c44f0cc97377afe4ee400be6168c73d8dbb8224dbe4b9', 'test_poliglota_luna.py': 'e30e215a28b122508e9e7e768c8f09ab79bb7a0da44dc44472047a83b966777b', 'test_sabiduria_luna.py': 'cc3db6845acfe39abb0c80c826bedd040b8c6744a610218aa37a7e37f9ebc964', 'test_telegram_luna.py': '081c55ca4c2c11aa7f0809995f0508e62c8731a9a068e63d6dcfbbc7dd1a032c', 'test_viajes_luna.py': 'a1682d65e7994383b4f6f84093418e852f1d6d81efe9ba41c508a8d22ea4b631', 'viajes_luna.py': '87e910d7948da9c3c696031312fa9dd0f03f080b1cb0b057a30585b19c6e2d75'}
def safe_legacy_relative(rel,h,old,new,*,previous=False):
    # The current public evidence establishes only these top-level paths.
    # A known byte sequence at an unknown/nested path is not a role grant.
    if not g.safe_relative(rel) or "/" in rel or rel.startswith("."):return False
    suffix=Path(rel).suffix.lower()
    if suffix in OTHER_TYPES:return h in PUBLIC_DOCS.get(rel,())
    if suffix not in CODE_TYPES:return False
    if not previous:
        return h==old.get(rel) or h in VARIANTS.get(rel,()) or h in EXTRAS.get(rel,())
    return (h==PREVIOUS_42.get(rel) or h==old.get(rel)
            or h in VARIANTS.get(rel,()) or h in EXTRAS.get(rel,()))

def read_manifest_checked(fd,old,new,*,previous=False):
    raw,mode,ident=g.read_at(fd,"manifest.json",g.MAX_MANIFEST)
    m=g.parse_manifest(raw)
    if any(not safe_legacy_relative(n,h,old,new,previous=previous) for n,h in m["files"].items()):
        # HOLD before opening any member, including private-looking code.
        stop("HELD_LEGACY_UNSUPPORTED_PATH")
    return raw,mode,ident,m

def checked_tree(rootfd,name,old,new,*,active=False,active_version="8.0.43"):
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
        raw,mode,mi,m=read_manifest_checked(fd,old,new,previous=not active)
        if active and m["version"]!=active_version:stop("HELD_ACTIVE_VERSION")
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
    got=g.top_snapshot(stage,allowed=dict(receipt.managed_new))
    if {n:x["sha256"] for n,x in got.items()}!=dict(receipt.managed_new) or any(x["mode"]!=0o600 for x in got.values()) or set(os.listdir(stage))!=set(dict(receipt.managed_new)):stop("HELD_STAGE_CHANGED")

# Bound child entry: OCR and its imports stay in a fresh interpreter, so an
# existing verified controller may already have loaded managed modules without
# sharing their mutable import state or subprocess hooks with this test.
OCR_ENTRY_SHA="15bb1db459b1901a89e8ec8c294593181f187645450ac0027737704d2e12d542"
OCR_HELPER_SHA="60abe614b4c622f2c7ab7b66461315414211aae1c13260a51ae5abdbd80e7a44"
# Verify the invoked entry again inside the fresh isolated interpreter.
# The parent file pin alone would leave a check-to-exec race.
OCR_ENTRY_BOOTSTRAP = """import hashlib,os,stat,sys
from pathlib import Path
name,pin,*args=sys.argv[1:]
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and len(args)==3):sys.exit(72)
path=Path(name);parent=path.parent
d=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
try:
 ds=os.fstat(d);ps=parent.lstat()
 if not stat.S_ISDIR(ds.st_mode) or ds.st_uid!=os.getuid() or ds.st_mode&0o022 or (ds.st_dev,ds.st_ino)!=(ps.st_dev,ps.st_ino):sys.exit(72)
 fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=d)
 try:
  st=os.fstat(fd);z=os.stat(path.name,dir_fd=d,follow_symlinks=False)
  ident=lambda x:(x.st_dev,x.st_ino,x.st_uid,x.st_gid,x.st_mode,x.st_nlink,x.st_size,x.st_ctime_ns,x.st_mtime_ns)
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o022 or not 0<st.st_size<=131072 or ident(st)!=ident(z):sys.exit(72)
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(131073)
  if len(raw)!=st.st_size or hashlib.sha256(raw).hexdigest()!=pin or ident(st)!=ident(os.fstat(fd)) or ident(st)!=ident(os.stat(path.name,dir_fd=d,follow_symlinks=False)):sys.exit(72)
 finally:os.close(fd)
 if (parent.lstat().st_dev,parent.lstat().st_ino)!=(ds.st_dev,ds.st_ino):sys.exit(72)
finally:os.close(d)
sys.argv=[name,*args]
exec(compile(raw,name,'exec',dont_inherit=True),{'__file__':name,'__name__':'__main__','__package__':None})
"""
def isolated_ocr(stage,model,binary,expected,*,child_env=None,child_cwd=None):
    if (expected.get("luna_ocr.py"),expected.get("luna_recursos.py"),expected.get("luna_auditoria_capacidades.py"))!=(o.OCR_SHA,o.RESOURCES_SHA,o.AUDIT_SHA):stop("HELD_OCR_RUNTIME")
    here=Path(__file__).parent.resolve(strict=True)
    with g.directory(here) as fd:
        for name,pin in (("ocr_preflight_entry_qa.py",OCR_ENTRY_SHA),("adaptive_ocr_preflight_qa.py",OCR_HELPER_SHA)):
            raw,_,_=g.read_at(fd,name,128*1024)
            if g.sha(raw)!=pin:stop("HELD_OCR_CHILD_SOURCE")
    env={k:v for k,v in os.environ.items() if k in {"HOME","TMPDIR","LANG","LC_ALL","PATH","PREFIX","LD_LIBRARY_PATH","TESSDATA_PREFIX"}} if child_env is None else dict(child_env)
    if any(k not in {"HOME","TMPDIR","LANG","LC_ALL","PATH","PREFIX","LD_LIBRARY_PATH","TESSDATA_PREFIX"} for k in env):stop("HELD_RUNTIME_ISOLATION")
    p=subprocess.run([str(Path(sys.executable).resolve(strict=True)),"-I","-S","-B","-c",OCR_ENTRY_BOOTSTRAP,str(here/"ocr_preflight_entry_qa.py"),OCR_ENTRY_SHA,str(stage),str(model),str(binary)],env=env,cwd=child_cwd,capture_output=True,timeout=120)
    if p.returncode!=0 or p.stderr or not 1<=len(p.stdout)<=8192:stop("HELD_OCR_RUNTIME")
    value=json.loads(p.stdout,object_pairs_hook=g.unique_pairs)
    fields={"TESSERACT","LANGS","AUTO3","LINE7","FALLBACK11","ENG_PIN","UNIFORM_NO_OCR","scope"}
    if type(value) is not dict or set(value)!=fields or not isinstance(value["TESSERACT"],str) or not re.fullmatch(r"tesseract [0-9]+\.[0-9]+\.[0-9]+(?:[ -][A-Za-z0-9.+-]+)?",value["TESSERACT"]) or value["scope"]!="synthetic existing runtime only":stop("HELD_OCR_RUNTIME")
    langs=value["LANGS"]
    if type(langs) is not list or not langs or len(langs)!=len(set(langs)) or "eng" not in langs or not set(langs)<={"spa","sqi","ita","eng"}:stop("HELD_OCR_RUNTIME")
    value["LANGS"]=tuple(langs)
    return value

def owner_isolated_ocr(layout,stage,model,binary,expected,runtime_env):
    """Owner HOME remains unchanged; only fresh OCR child gets scratch HOME.
    Private stage parent is the future single installer's release directory.
    Caller must authenticate physical layout/runtime and source before this.
    """
    if not layout.check():stop("HELD_RUNTIME_ISOLATION")
    release=layout.home/".luna-release";stage=Path(stage)
    if stage.parent!=release or stage.resolve(strict=True)!=stage or release.resolve(strict=True)!=release:stop("HELD_RUNTIME_ISOLATION")
    with g.directory(release) as d:
        before=os.fstat(d)
        if before.st_uid!=os.getuid() or stat.S_IMODE(before.st_mode)!=0o700:stop("HELD_RUNTIME_ISOLATION")
        if (g.directory_id(before),before.st_gid)!=(g.directory_id(release.lstat()),release.lstat().st_gid):stop("HELD_RUNTIME_ISOLATION")
        with tempfile.TemporaryDirectory(prefix="ocr-preflight.",dir=release) as folder:
            scratch=Path(folder);h=scratch/"home";t=scratch/"tmp"
            for p in (h,t):p.mkdir(mode=0o700)
            if scratch.resolve(strict=True)!=scratch or scratch.is_relative_to(layout.root):stop("HELD_RUNTIME_ISOLATION")
            env=dict(runtime_env)
            if "HOME" in env or "TMPDIR" in env:stop("HELD_RUNTIME_ISOLATION")
            env.update(HOME=str(h),TMPDIR=str(t))
            result=isolated_ocr(stage,model,binary,expected,child_env=env,child_cwd=str(scratch))
        if (g.directory_id(before),before.st_gid)!=(g.directory_id(os.fstat(d)),os.fstat(d).st_gid) or (g.directory_id(before),before.st_gid)!=(g.directory_id(release.lstat()),release.lstat().st_gid) or not layout.check():stop("HELD_RUNTIME_ISOLATION")
    return result

def map_runtime(root,stage,binary,model,mode,receipt):
    root=Path(root).resolve(strict=True)
    if mode=="TERMUX_EVAL":
        # Exact ARM Android layout is independently checked. The previous
        # parent rejected the real owner HOME as an ancestor of live Luna.
        from owner_runtime_layout import inspect_production
        layout=inspect_production()
        if root!=layout.root:stop("HELD_RUNTIME_ISOLATION")
        facts=runtime(root,binary,mode)
        # No inherited key, provider, PYTHONPATH, arbitrary loader path or cwd.
        # Tesseract uses its existing canonical runtime and language folder.
        runtime_env={"PATH":str(PREFIX/"bin")+":/system/bin","PREFIX":str(PREFIX),"LANG":"C.UTF-8","LD_LIBRARY_PATH":str(PREFIX/"lib")}
        tess=PREFIX/"share/tessdata"
        if tess.is_dir() and tess.resolve(strict=True)==tess:runtime_env["TESSDATA_PREFIX"]=str(tess)
        result=owner_isolated_ocr(layout,stage,model,binary,dict(receipt.managed_new),runtime_env)
    else:
        for k in ("HOME","TMPDIR"):
            value=os.environ.get(k)
            if not value:stop("HELD_RUNTIME_ISOLATION")
            p=Path(value)
            if p.resolve(strict=True)!=p or p==root or root in p.parents or (p in root.parents and not (mode=="HOST_QA" and k=="TMPDIR")) or not a.owned_dir(p.lstat()) or stat.S_IMODE(p.lstat().st_mode)!=0o700:stop("HELD_RUNTIME_ISOLATION")
        if Path(tempfile.gettempdir()).resolve(strict=True)!=Path(os.environ["TMPDIR"]):stop("HELD_RUNTIME_ISOLATION")
        facts=runtime(root,binary,mode)
        result=isolated_ocr(stage,model,binary,dict(receipt.managed_new))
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
