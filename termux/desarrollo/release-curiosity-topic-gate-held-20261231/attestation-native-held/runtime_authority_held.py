"""HELD bridge from independent release attestation to exact local ARM bytes.

No signing, installation, network, imports from the live Luna tree or execution
of native engines. Caller must be the independently verified launcher, supplying
its approved Policy and manifest hash; this file does not establish that trust.
The candidate JSON alone is never authority, and admission is not functional QA.
"""
import hashlib, json, os, re, stat, subprocess, sys, types, zipfile
from contextlib import contextmanager
from pathlib import Path
from verify_attestation import Held, file, hexn, pairs, require, stamp, verify

PREFIX = 'termux/desarrollo/release-curiosity-topic-gate-held-20261231/inline-composition-held/'
CANDIDATE = PREFIX + 'arm-runtime-candidate-held.json'
STAGE = PREFIX + 'final-source-stage-held/'
STAGE_FILES = frozenset(('product-map.json', 'source-pins.sha256', 'inline_reader_binding_held.py',
    'inline_http_parent_held.py', 'inline_http_child_held.py', 'public_inline_reader_held.py',
    'voice_binding_held.py', 'voice_runtime_held.py'))
MANIFEST = 'LUNA-PUBLIC-MANIFEST-HELD.json'

def sha(raw): return hashlib.sha256(raw).hexdigest()

def read_pinned(path, pin, limit):
    before = file(path, limit, pin)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        require(stamp(os.fstat(fd)) == before, 'runtime file replaced')
        with os.fdopen(fd, 'rb', closefd=False) as f: raw = f.read(limit + 1)
        require(len(raw) <= limit and sha(raw) == pin and stamp(os.fstat(fd)) == stamp(Path(path).lstat()) == before,
                'runtime bytes changed')
        return raw
    finally: os.close(fd)

def decode(raw): return json.loads(raw, object_pairs_hook=pairs)

def archive_inputs(raw, approved_manifest_sha):
    """Structural gate only. Called on cryptographically verified bytes."""
    import io
    require(hexn(approved_manifest_sha, 64), 'independent manifest pin')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        items = z.infolist(); names = [x.filename for x in items]
        require(0 < len(items) <= 1025 and len(names) == len(set(names)) and MANIFEST in names, 'archive scope')
        require(sum(x.file_size for x in items) <= 64*1024*1024 + 512*1024, 'archive bound')
        for x in items:
            require(x.compress_type == zipfile.ZIP_STORED and not x.flag_bits & 1 and x.create_system == 3 and
                    stat.S_ISREG(x.external_attr >> 16) and 0 < x.file_size <= 8*1024*1024,
                    'archive entry type')
        require(z.getinfo(MANIFEST).file_size <= 512*1024, 'manifest bound')
        mraw = z.read(MANIFEST); require(sha(mraw) == approved_manifest_sha, 'manifest not approved')
        m = decode(mraw)
        require(type(m) is dict and set(m) == {'schema','commit','files'} and
                m['schema'] == 'LUNA-PUBLIC-SOURCE-BUNDLE-HELD-V1' and hexn(m['commit'],40) and
                type(m['files']) is list, 'manifest schema')
        entries = {}
        for e in m['files']:
            require(type(e) is dict and set(e) == {'path','sha256','size','mode'}, 'manifest entry')
            n = e['path']
            require(type(n) is str and n != MANIFEST and n not in entries and n in names and
                    n.startswith(('termux/desarrollo/','docs/')) and len(n) <= 256 and
                    all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}', c) for c in n.split('/')) and
                    hexn(e['sha256'],64) and type(e['size']) is int and e['size'] == z.getinfo(n).file_size and
                    e['mode'] in ('100644','100755') and stat.S_IMODE(z.getinfo(n).external_attr >> 16) == int(e['mode'][-3:],8),
                    'manifest path or metadata')
            require(sha(z.read(n)) == e['sha256'], 'archive entry pin')
            entries[n] = e
        require(set(entries) | {MANIFEST} == set(names) and list(entries) == sorted(entries), 'archive differs from manifest')
        needed = {CANDIDATE} | {STAGE+n for n in STAGE_FILES}
        require(needed <= set(entries), 'runtime authority not in signed subject')
        # The launcher consumes this stage pin list separately. An authenticated
        # archive must not carry a stale or contradictory list of source digests.
        expected_pins = ''.join(f"{entries[STAGE+n]['sha256']}  {n}\n"
                                for n in sorted(STAGE_FILES - {'source-pins.sha256'})).encode('ascii')
        require(z.read(STAGE+'source-pins.sha256') == expected_pins, 'stage source pins inconsistent')
        candidate = decode(z.read(CANDIDATE)); product = decode(z.read(STAGE+'product-map.json'))
        require(candidate['schema'] == 'LUNA-ARM-RUNTIME-CANDIDATE-HELD-V1' and
                candidate['state'] == 'HELD_NOT_RELEASE_AUTHORITY' and candidate['abi'] == 'aarch64' and
                candidate['android_api'] == 35 and candidate['product_map']['entries'] == 206 and
                entries[STAGE+'product-map.json']['sha256'] == candidate['product_map']['sha256'] and
                type(product) is dict and len(product) == 206 and all(re.fullmatch(r'[A-Za-z0-9_]+[.]py', n) and hexn(h,64) for n,h in product.items()),
                'ARM candidate or product map mismatch')
        pins = candidate['expected']
        require(all(hexn(h,64) for h in (pins['ca']['sha256'], pins['quickjs']['sha256'],
                pins['voice']['manifest_sha256'], pins['voice']['binary_sha256'])) and
                pins['voice']['files'] == 535, 'runtime pin schema')
        return pins, {n: entries[STAGE+n]['sha256'] for n in STAGE_FILES}

def check_local(pins, source, authority, quickjs, voice_root, voice_manifest):
    authority, quickjs, voice_root, voice_manifest = map(Path,(authority,quickjs,voice_root,voice_manifest))
    for p in (authority,quickjs,voice_root,voice_manifest):
        require(p.is_absolute() and p.resolve(strict=True) == p, 'runtime path scope')
    for n,h in source.items(): file(authority/n, 512*1024, h)
    file(authority/'trusted-ca.pem',256*1024,pins['ca']['sha256'])
    file(quickjs,5*1024*1024,pins['quickjs']['sha256'],executable=True)
    raw = read_pinned(voice_manifest,pins['voice']['manifest_sha256'],256*1024)
    m = decode(raw)
    require(type(m) is dict and set(m) == {'schema','abi','files'} and m['schema'] == 'LUNA-VOICE-RUNTIME-HELD-V1' and m['abi'] == 'aarch64', 'voice schema or ABI')
    fs = m['files']; require(type(fs) is dict and len(fs) == pins['voice']['files'] and
        fs['bin/luna-voice-stream']['sha256'] == pins['voice']['binary_sha256'] and 'share/espeak-ng-data/voices/!v/f3' in fs, 'voice manifest scope')
    expected_dirs = {'.'}; total=0
    for n,e in fs.items():
        require(type(n) is str and len(n)<=256 and n.startswith(('bin/','lib/','share/espeak-ng-data/')) and
                all(re.fullmatch(r'[A-Za-z0-9_!.+ -]{1,128}',x) and x.strip()==x and x not in ('.','..') for x in n.split('/')) and
                type(e) is dict and set(e)=={'bytes','sha256','mode'} and type(e['bytes']) is int and 0<e['bytes']<=32*1024*1024 and
                e['mode'] in (0o600,0o700) and hexn(e['sha256'],64), 'voice file entry')
        expected_dirs.update(str(p) for p in Path(n).parents); total+=e['bytes']
    require(total <= 160*1024*1024, 'voice size limit')
    seen=set(); dirs=set()
    def walk_error(exc):
        raise Held('voice directory scan failed') from exc
    for d,sub,files in os.walk(voice_root,followlinks=False,onerror=walk_error):
        p=Path(d); rel=str(p.relative_to(voice_root)); s=p.lstat()
        require(rel in expected_dirs and p.resolve(strict=True)==p and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o700,'voice directory')
        dirs.add(rel)
        for n in sub:
            require(str((p/n).relative_to(voice_root)) in expected_dirs and not (p/n).is_symlink(),
                    'unexpected voice directory or symlink')
        for n in files:
            q=p/n; k=str(q.relative_to(voice_root)); require(k in fs,'unexpected voice file')
            e=fs[k]; ident=file(q,32*1024*1024,e['sha256'],executable=(k=='bin/luna-voice-stream'))
            st=q.lstat(); require(stamp(st)==ident and st.st_uid==os.getuid() and st.st_size==e['bytes'] and stat.S_IMODE(st.st_mode)==e['mode'],'voice bytes or metadata')
            seen.add(k)
    require(seen==set(fs) and dirs==expected_dirs,'voice incomplete tree')
    return {'quickjs_sha256':pins['quickjs']['sha256'],'voice_manifest_sha256':pins['voice']['manifest_sha256'],'ca_sha256':pins['ca']['sha256']}

def _verified_inputs(gh, artifact, bundle, root, scratch, policy, approved_manifest_sha,
                     authority, quickjs, voice_root, voice_manifest):
    """Authenticate the exact release and bytes; only for the trusted launcher."""
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android' and
            os.uname().machine in ('aarch64','arm64'), 'ARM Android required (not physical proof)')
    require(subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],env={'PATH':'/system/bin'},timeout=3).strip()==b'35', 'Android API 35 required')
    require(policy.repo=='alfonsmalci-byte/Alfons-Malci' and policy.repo_id=='1362683537' and policy.owner_id=='326993768', 'release repository authority')
    proof = verify(gh,artifact,bundle,root,scratch,policy)
    raw = read_pinned(Path(artifact),policy.artifact_sha,min(policy.artifact_limit,65*1024*1024))
    pins,source = archive_inputs(raw,approved_manifest_sha)
    local = check_local(pins,source,authority,quickjs,voice_root,voice_manifest)
    return proof, pins, source, local

def verify_runtime(gh, artifact, bundle, root, scratch, policy, approved_manifest_sha,
                   authority, quickjs, voice_root, voice_manifest):
    """Only a pre-admission receipt. Runtime bindings must recheck inside lease."""
    proof, _, _, local = _verified_inputs(gh, artifact, bundle, root, scratch, policy,
                                         approved_manifest_sha, authority, quickjs,
                                         voice_root, voice_manifest)
    return {'status':'ATTESTED_ARM_BYTES_PRECHECK_ONLY','attestation':proof,'runtime':local,
            'functional_verified':False,'installation_authorized':False}


@contextmanager
def bound_telegram_runtimes(gh, artifact, bundle, root, scratch, release_policy,
                           approved_manifest_sha, authority, quickjs, voice_root,
                           voice_manifest, managed_policy, work, runtime_env):
    """HELD launcher handoff; enter only inside the authenticated Telegram role lease.

    The caller must independently verify its own launcher, interpreter, loader,
    stdlib and helpers. This function neither establishes that trust nor starts
    Telegram. No caller-supplied renderer, transport or fallback is accepted.
    Consume the returned keyword arguments within this context under the lease.
    """
    mp = sys.modules.get('adaptive_managed_maintenance_qa')
    opaque = sys.modules.get('owner_opaque_steady_held')
    require(mp is not None, 'verified launcher helpers absent')
    allowed = (mp.ManagedPolicy,) if opaque is None else (mp.ManagedPolicy, opaque.Policy)
    require(type(managed_policy) in allowed, 'managed role policy required')
    require(managed_policy.ready() is True, 'managed role not ready')
    policy_pin = managed_policy.pin
    proof, pins, source, local = _verified_inputs(
        gh, artifact, bundle, root, scratch, release_policy, approved_manifest_sha,
        authority, quickjs, voice_root, voice_manifest)
    authority, work = Path(authority), Path(work)
    names = ('inline_reader_binding_held', 'voice_binding_held')
    require(all(n not in sys.modules for n in names), 'ambient binding already imported')
    require(type(runtime_env) is dict, 'native reader environment required')
    # The bounded HTTP parent validates the actual interpreter/environment.
    # Its production identity is still an independent release-launcher gate.
    env = dict(runtime_env)
    loaded = {}
    active = False
    def guard():
        require(active and managed_policy.pin == policy_pin and managed_policy.ready() is True,
                'runtime binding outside authenticated lease')
    def guarded(fn):
        def call(*args, **kwargs):
            guard()
            result = fn(*args, **kwargs)
            guard()
            return result
        return call
    with mp.verified_imports(managed_policy):
        try:
            require(managed_policy.pin == policy_pin and managed_policy.ready() is True,
                    'managed role changed before binding')
            for n in names:
                require(n not in sys.modules, 'binding scope changed')
                raw = read_pinned(authority/(n+'.py'), source[n+'.py'], 512*1024)
                mod = types.ModuleType(n)
                loaded[n] = mod
                sys.modules[n] = mod
                exec(compile(raw, '<attested '+n+'>', 'exec', dont_inherit=True), mod.__dict__)
                require(sys.modules.get(n) is mod, 'binding module changed')
            inline = loaded[names[0]].bind_inline(
                managed_policy, authority, work, quickjs, pins['quickjs']['sha256'],
                runtime_env=env)
            voice = loaded[names[1]].bind_voice(
                managed_policy, authority, voice_root, voice_manifest,
                pins['voice']['manifest_sha256'], work)
            require(callable(inline) and callable(voice), 'runtime binding incomplete')
            require(check_local(pins, source, authority, quickjs, voice_root, voice_manifest) == local,
                    'runtime authority changed during binding')
            active = True
            guard()
            yield {'lector_js_inline':guarded(inline), 'runtime_voz':guarded(voice)}
            guard()
        finally:
            active = False
            for n, mod in reversed(tuple(loaded.items())):
                if sys.modules.get(n) is mod:
                    del sys.modules[n]
