#!/usr/bin/env bash
# Luna Autónoma @TARGET_NAME@; solo actualiza org.luna.autonoma.
set +x
set -Eeuo pipefail
umask 077
export LC_ALL=C
die() { printf 'LUNA: %s\n' "$*" >&2; exit 1; }
cert=abc76532eeb8d0de20f9da951a801c711401fdbcd0946b86656827b8e0a3c91b
apksha=@APK_SHA@
bytes=@APK_BYTES@
release=@TARGET_CODE@
release_name=@TARGET_NAME@
pkgname=org.luna.autonoma
key=${LUNA_SIGNING_IDENTITY:-"$HOME/.ssh/@KEY_BASENAME@"}
downloads="$HOME/storage/downloads"
[[ -d $downloads && -r $downloads ]] || downloads=/sdcard/Download
bundle=${1:-"$downloads/Actualizar-Luna.zip"}
backup=${2:-"$downloads/Luna-Respaldo-Firma-Cifrado.zip"}
(( $# <= 2 )) || die "Uso: ZIP_DE_ACTUALIZACIÓN [ZIP_DE_RESPALDO]"
[[ -t 0 ]] || die "Ejecuta el instalador desde la pantalla de Termux."
[[ -f $bundle && -r $bundle ]] || die "No encuentro el ZIP de actualización en Descargas."
if [[ ! -f $backup && $# -lt 2 ]]; then
  shopt -s nullglob
  copias=("$downloads"/Luna-Respaldo-Firma-Cifrado*.zip)
  if (( ${#copias[@]} == 1 )); then backup=${copias[0]}; fi
  shopt -u nullglob
fi
[[ -f $backup && -r $backup ]] || die "Deja Luna-Respaldo-Firma-Cifrado.zip en Descargas."
[[ -f $key && -r $key && ! -L $key ]] || die "No encuentro tu clave privada local de firma. No la envíes."
[[ -n ${PREFIX:-} && -x $PREFIX/bin/pkg ]] || die "Abre este instalador en Termux."
for check in pm getprop termux-open; do command -v "$check" >/dev/null || die "Termux no puede acceder a $check."; done
[[ $(getprop ro.build.version.sdk) =~ ^[0-9]+$ ]] || die "No pude leer tu versión de Android."
(( $(getprop ro.build.version.sdk) >= 35 )) || die "Esta edición requiere Android 15 o posterior."
[[ ,$(getprop ro.product.cpu.abilist), == *,arm64-v8a,* ]] || die "Esta edición necesita Android ARM64."
if ! pm_result=$(pm path "$pkgname" </dev/null 2>/dev/null); then
    pm_result=$(env -u LD_PRELOAD -u LD_LIBRARY_PATH PATH=/system/bin /system/bin/cmd package path "$pkgname" </dev/null 2>/dev/null) ||
        die "[ANDROID_QUERY_FAILED] Termux no pudo consultar el gestor de paquetes. No confirma que Luna falte."
fi
[[ -n $pm_result ]] ||
    die "[ANDROID_PACKAGE_NOT_VISIBLE] Android no mostró Luna a Termux. No desinstales ni crees otra Luna."
mapfile -t current < <(sed -nE 's|^package:(/[^[:cntrl:]]+/base\.apk)$|\1|p' <<<"$pm_result")
[[ ${#current[@]} == 1 ]] ||
    die "[ANDROID_PACKAGE_PATH_INVALID] Android no devolvió un único APK base válido."
[[ -f ${current[0]} && -r ${current[0]} ]] ||
    die "[ANDROID_APK_UNREADABLE] Android mostró Luna, pero Termux no puede leer su APK base."
missing=()
for dep in python age apksigner java; do command -v "$dep" >/dev/null || missing+=("$dep"); done
if (( ${#missing[@]} )); then
  printf 'Preparando herramientas gratuitas de Termux: %s\n' "${missing[*]}"
  "$PREFIX/bin/pkg" install -y "${missing[@]}" || die "Termux no pudo instalar las herramientas necesarias."
fi
command -v keytool >/dev/null || die "Falta keytool (Java, dependencia de apksigner)."
apksig_jar="$PREFIX/share/java/apksigner.jar"
[[ -f $apksig_jar && -r $apksig_jar ]] || die "[TERMUX_APKSIG_MISSING] Falta el lector de manifiestos de apksigner en Termux."
work=$(mktemp -d "$HOME/.luna-firma.XXXXXXXX") || die "No pude preparar una carpeta privada."
cleanup() { rm -rf -- "$work"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
identity() {
  local report digests
  report=$(apksigner verify --verbose --print-certs "$1" 2>/dev/null) || return 1
  grep -Eq '^Verified using v[23] scheme .*: true$' <<<"$report" || return 1
  digests=$(sed -nE 's/^(Signer #[0-9]+ |V[0-9]+(\.[0-9]+)* Signer: )certificate SHA-256 digest: ([[:xdigit:]]{64})$/\3/p' <<<"$report" |
    tr '[:upper:]' '[:lower:]' | sort -u)
  [[ -n $digests ]] || return 1
  [[ $digests == "$cert" ]] || return 2
}
cat >"$work/LunaManifest.java" <<'LUNA_MANIFEST'
import java.nio.ByteBuffer;
import java.util.zip.ZipFile;
import com.android.apksig.internal.apk.AndroidBinXmlParser;

class LunaManifest {
    static final String SYSTEM_NS="http://schemas.android.com/apk/res/android";
    static final int LIMIT=512 * 1024;

    private static void require(boolean valid) {
        if (!valid) throw new IllegalArgumentException();
    }

    public static void main(String[] args) {
        try (ZipFile apk=new ZipFile(args[0])) {
            var entries=apk.stream().filter(e->e.getName().equals("AndroidManifest.xml")).limit(2).toList();
            require(entries.size()==1);
            var entry=entries.get(0);
            require(entry.getSize()>0&&entry.getSize()<=LIMIT);
            byte[] binary;
            try(var manifest=apk.getInputStream(entry)){binary=manifest.readNBytes(LIMIT+1);}
            require(binary.length==entry.getSize());
            var xml=new AndroidBinXmlParser(ByteBuffer.wrap(binary));
            String pkg=null;
            Integer version=null;
            boolean foundRoot=false, foundApp=false, foundMajor=false, foundExtract=false, extract=false;
            for(int event;(event=xml.next())!=AndroidBinXmlParser.EVENT_END_DOCUMENT;){
                if(event!=AndroidBinXmlParser.EVENT_START_ELEMENT)continue;
                int depth=xml.getDepth();
                if(depth==1) {
                    require(!foundRoot&&"manifest".equals(xml.getName())&&noNamespace(xml.getNamespace()));
                    foundRoot=true;
                    for(int i=0;i<xml.getAttributeCount();i++){
                        String ns=xml.getAttributeNamespace(i), name=xml.getAttributeName(i);
                        if(noNamespace(ns)&&"package".equals(name)){
                            require(pkg==null&&xml.getAttributeValueType(i)==AndroidBinXmlParser.VALUE_TYPE_STRING);
                            pkg=xml.getAttributeStringValue(i);
                        }else if(SYSTEM_NS.equals(ns)&&"versionCode".equals(name)){
                            require(version==null&&xml.getAttributeValueType(i)==AndroidBinXmlParser.VALUE_TYPE_INT);
                            version=xml.getAttributeIntValue(i);
                        }else if(SYSTEM_NS.equals(ns)&&"versionCodeMajor".equals(name)){
                            require(!foundMajor&&xml.getAttributeValueType(i)==AndroidBinXmlParser.VALUE_TYPE_INT
                                &&xml.getAttributeIntValue(i)==0);
                            foundMajor=true;
                        }
                    }
                } else if(depth==2&&"application".equals(xml.getName())&&noNamespace(xml.getNamespace())){
                    require(!foundApp);
                    foundApp=true;
                    for(int i=0;i<xml.getAttributeCount();i++){
                        if(!SYSTEM_NS.equals(xml.getAttributeNamespace(i))||
                            !"extractNativeLibs".equals(xml.getAttributeName(i)))continue;
                        require(!foundExtract&&xml.getAttributeValueType(i)==AndroidBinXmlParser.VALUE_TYPE_BOOLEAN);
                        foundExtract=true;
                        extract=xml.getAttributeBooleanValue(i);
                    }
                }
            }
            require(foundRoot&&foundApp&&"org.luna.autonoma".equals(pkg)&&version!=null&&version>0&&version<=999999999);
            System.out.println(version+" "+extract);
        } catch(Exception failure) {
            System.exit(1);
        }
    }

    private static boolean noNamespace(String value) { return value==null||value.isEmpty(); }
}
LUNA_MANIFEST
manifest_info() {
  local data
  data=$(java -cp "$apksig_jar" "$work/LunaManifest.java" "$1" </dev/null 2>/dev/null) || return 1
  [[ $data =~ ^[1-9][0-9]{0,8}\ (true|false)$ ]] || return 1
  printf '%s\n' "$data"
}
if identity "${current[0]}"; then
  :
else
  case $? in
    2) die "[ANDROID_SIGNER_MISMATCH] La firma de Luna no coincide. No cambies la clave ni desinstales." ;;
    *) die "[ANDROID_SIGNER_UNVERIFIED] No pude comprobar la firma del APK instalado. No se tocó Luna." ;;
  esac
fi
old_info=$(manifest_info "${current[0]}") || die "[ANDROID_MANIFEST_INVALID] No pude comprobar paquete y versión de Luna instalada."
old=${old_info%% *}
if (( old == release )); then
  printf 'Luna %s ya está instalada con la firma correcta. No cambié nada.\n' "$release_name"
  exit 0
fi
(( old < release )) || die "La versión instalada es más reciente. No se modificó."
python - "$bundle" "$backup" "$work" "$apksha" "$bytes" <<'PY' || die "El ZIP o su APK no pasó la comprobación de integridad."
import hashlib, pathlib, sys, zipfile
bundle, backup, root, apksha, bytes = sys.argv[1:]
root = pathlib.Path(root)
try:
    for source, member, lower, upper in [(bundle, "app-release-unsigned.apk", int(bytes), int(bytes)), (backup, "firma-luna.tar.gz.age", 100, 131072)]:
        with zipfile.ZipFile(source) as z:
            infos = [i for i in z.infolist() if i.filename == member]
            assert len(infos) == 1 and lower <= infos[0].file_size <= upper
            data = z.read(infos[0])
            if source == bundle:
                assert hashlib.sha256(data).hexdigest() == apksha
            else:
                assert data.startswith(b"age-encryption.org/v1\n")
            (root / member).write_bytes(data)
except (AssertionError, OSError, ValueError, zipfile.BadZipFile, RuntimeError):
    sys.exit(1)
PY
apk="$work/app-release-unsigned.apk"
unsigned_info=$(manifest_info "$apk") || die "[UPDATE_MANIFEST_INVALID] No pude comprobar el paquete del APK del ZIP."
[[ ${unsigned_info%% *} == "$release" ]] || die "El APK no corresponde a la actualización esperada."
printf 'Firma instalada y APK comprobados. Abriendo el respaldo solo en este móvil.\n'
age --decrypt -i "$key" -o "$work/firma.tar.gz" "$work/firma-luna.tar.gz.age" || die "La clave local no abrió el respaldo. No hubo ningún cambio en Luna."
python - "$work" <<'PY' || die "No encontré un almacén de firma válido en el respaldo."
import gzip, io, json, pathlib, re, sys, tarfile
root = pathlib.Path(sys.argv[1])
try:
    with gzip.open(root / "firma.tar.gz", "rb") as stream:
        raw = stream.read(262145)
    assert len(raw) <= 262144
    keys, found = [], []
    def add(s):
        if isinstance(s, str) and 1 <= len(s) <= 256 and s.isprintable() and s not in found:
            found.append(s)
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        members = archive.getmembers()
        assert len(members) <= 30
        for member in members:
            if not member.isfile() or not 1 <= member.size <= 32768:
                continue
            data = archive.extractfile(member).read()
            name = pathlib.PurePosixPath(member.name).name.lower()
            if name.endswith((".p12", ".pfx", ".pkcs12", ".jks", ".keystore")):
                keys.append(data); continue
            try:
                txt = data.decode("utf-8-sig")
            except UnicodeError:
                continue
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    for k,v in obj.items():
                        if re.search(r"pass|contrase|clave|pwd", k, re.I):
                            add(v)
            except ValueError:
                pass
            for line in txt.splitlines()[:40]:
                line = line.strip()
                match = re.match(r"[^:=]{1,80}\s*[:=]\s*(.+)", line)
                if match:
                    add(match[1].strip().strip("\x22\x27"))
                add(line)
    assert len(keys) == 1 and found
    (root / "store.p12").write_bytes(keys[0])
    (root / "candidates").write_text("\n".join(found[:64]) + "\n", encoding="utf-8")
except (AssertionError, OSError, ValueError, EOFError, tarfile.TarError):
    sys.exit(1)
PY
passfile="$work/pass"
while IFS= read -r candidate; do
  printf '%s\n' "$candidate" > "$passfile"
  if keytool -list -keystore "$work/store.p12" -storepass:file "$passfile" >/dev/null 2>&1; then
    opened=1
    break
  fi
done < "$work/candidates"
unset candidate
[[ ${opened:-0} == 1 ]] || die "El respaldo no contiene una contraseña utilizable para el almacén. No compartas contraseñas."
signed="$work/Luna-AI-Autonoma-${release_name}.apk"
apksigner sign --ks "$work/store.p12" --ks-pass "file:$passfile" \
    --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled true --v4-signing-enabled false \
    --out "$signed" "$apk" >"$work/sign.log" 2>&1 || die "No se pudo firmar el APK con el almacén recuperado."
identity "$signed" || die "El certificado recuperado no coincide. No se abrirá el instalador."
signed_info=$(manifest_info "$signed") || die "No pude comprobar el manifiesto firmado."
[[ $signed_info == "$unsigned_info" ]] || die "El APK firmado no coincide con el paquete y la versión esperados."
extract=${signed_info##* }
python - "$signed" "$extract" <<'PYALIGN' || die "El APK firmado no cumple la alineación de 16 KB."
import struct, sys, zipfile
def require(condition):
    if not condition: sys.exit(1)
with zipfile.ZipFile(sys.argv[1]) as app, open(sys.argv[1], "rb") as raw:
    libraries = [i for i in app.infolist() if i.filename.startswith("lib/") and i.filename.endswith(".so")]
    require(bool(libraries))
    for so in libraries:
        if so.compress_type == zipfile.ZIP_STORED:
            raw.seek(so.header_offset)
            header = raw.read(30)
            name_len, extra_len = struct.unpack_from("<HH", header, 26)
            require(header[:4] == b"PK\x03\x04" and (so.header_offset + 30 + name_len + extra_len) % 16384 == 0)
        else:
            require(sys.argv[2] == "true")
        with app.open(so) as lib:
            elf = lib.read(65536)
        require(elf[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", elf, 18)[0] == 183)
        phoff = struct.unpack_from("<Q", elf, 32)[0]
        size, count = struct.unpack_from("<HH", elf, 54)
        require(size == 56 and 0 < count and phoff + size * count <= len(elf))
        load = 0
        for off in range(phoff, phoff + size * count, size):
            kind, _, pos, va, _, _, _, align = struct.unpack_from("<IIQQQQQQ", elf, off)
            if kind == 1: # PT_LOAD
                load += 1
                require(align >= 16384 and (va - pos) % 16384 == 0)
        require(load > 0)
PYALIGN
# El proveedor de Termux entrega un URI de solo lectura al instalador de Android.
# No se desinstala, se borra ni se toca la base de datos de Luna.
[[ -d $downloads && -w $downloads ]] || die "Termux no tiene permiso para escribir en Descargas."
output=$(mktemp "$downloads/Luna-AI-Autonoma-${release_name}-XXXXXX.apk") || die "No pude reservar el APK en Descargas."
if ! cp -- "$signed" "$output" || ! cmp -s -- "$signed" "$output"; then
  rm -f -- "$output"
  die "No pude guardar el APK verificado en Descargas."
fi
cleanup
trap - EXIT INT TERM HUP
printf 'APK firmado y verificado. Confirma ACTUALIZAR en Android; no desinstales Luna.\n'
printf 'Archivo: %s\n' "${output##*/}"
termux-open --view --content-type application/vnd.android.package-archive "$output" || true
printf 'Si no se abrió Android, abre ese APK desde Descargas y elige Actualizar.\n'
