package org.luna.installer.transportqa;

import android.app.Instrumentation;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Bundle;
import android.os.SystemClock;
import java.io.EOFException;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.net.URI;
import java.security.MessageDigest;
import java.util.List;

public final class TransportProbe extends Instrumentation {
    private static final String PKG = "org.luna.files";
    private static final String APK_DIGEST = "396c5c29a272dfc8c6ac12e78fd4fd15581dcc9a3834bb36d87b2ec625a56cfc";
    private static final String APK_CERT = "caf2d3cdab23d77375f801dbd74cb72c30cab9f405a0ade42b4cc70562c52651";
    private static final URI ASSET = URI.create("https://github.com/alfonsmalci-byte/Alfons-Malci/releases/download/luna-files-v1.0.0/LUNA-Files.apk");
    private static final long TOTAL = 18204873;
    private static final long PREFIX = 1048576;

    @Override public void onCreate(Bundle args) { super.onCreate(args); start(); }

    @Override public void onStart() {
        Bundle result = new Bundle();
        File temp = null;
        try {
            Context target = getTargetContext();
            ConnectivityManager cm = target.getSystemService(ConnectivityManager.class);
            Network n = null;
            boolean foundNetwork = false, validated = false, metered = true;
            long deadline = SystemClock.elapsedRealtime() + 75000;
            do {
                n = cm.getActiveNetwork();
                foundNetwork = n != null;
                NetworkCapabilities caps = n == null ? null : cm.getNetworkCapabilities(n);
                validated = caps != null && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED);
                metered = cm.isActiveNetworkMetered() || caps == null
                        || !caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED);
                if (foundNetwork && validated && !metered) break;
                SystemClock.sleep(1500);
            } while (SystemClock.elapsedRealtime() < deadline);
            check(foundNetwork && validated && !metered, "real network not eligible: present=" + foundNetwork
                  + ", validated=" + validated + ", metered=" + metered);

            ClassLoader loader = target.getClassLoader();
            Class<?> type = loader.loadClass("org.luna.installer.TrustedCatalog");
            Object singleton = type.getField("INSTANCE").get(null);
            List<?> feed = (List<?>) call(singleton, "fetch", new Class<?>[0]);
            Object row = null;
            for (Object item : feed) if ("files".equals(get(item,"getId"))) row = item;
            check(row != null, "signed public row absent");
            check("luna-files-v1.0.0".equals(get(row,"getTag")) && "LUNA-Files.apk".equals(get(row,"getAsset")), "row asset changed");
            Object release = get(row, "getRelease");
            check(PKG.equals(get(release,"getPkg")) && APK_DIGEST.equals(get(release,"getHash"))
                  && TOTAL == (Long)get(release,"getSize") && "1.0.0".equals(get(release,"getVersion")), "signed row changed");

            Class<?> bound = loader.loadClass("org.luna.installer.CatalogBoundTransport");
            Constructor<?> constructor = bound.getDeclaredConstructor(Context.class, URI.class, long.class);
            constructor.setAccessible(true);
            Object transport = constructor.newInstance(target, ASSET, TOTAL);
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            temp = File.createTempFile("verified-public-fixture-", ".apk", target.getCacheDir());
            try (FileOutputStream out = new FileOutputStream(temp)) {
                Object first = call(transport, "resume", new Class<?>[]{long.class}, 0L);
                try (InputStream in = (InputStream)get(first,"getInput")) {
                    verifySource(first, 0L);
                    copyExact(in, out, digest, PREFIX);
                }
                check(temp.length() == PREFIX, "wrong retained prefix");
                Object resumed = call(transport, "resume", new Class<?>[]{long.class}, PREFIX);
                try (InputStream in = (InputStream)get(resumed,"getInput")) {
                    verifySource(resumed, PREFIX);
                    copyExact(in, out, digest, TOTAL-PREFIX);
                    check(in.read() == -1, "unexpected trailing bytes");
                }
            }
            check(temp.length()==TOTAL && APK_DIGEST.equals(hex(digest.digest())), "apk content hash mismatch");
            PackageInfo info = target.getPackageManager().getPackageArchiveInfo(temp.getPath(), PackageManager.GET_SIGNING_CERTIFICATES);
            check(info != null && PKG.equals(info.packageName) && info.getLongVersionCode()==(Long)get(release,"getCode") && info.signingInfo!=null, "apk identity mismatch");
            Signature[] cert = info.signingInfo.getApkContentsSigners();
            check(cert.length==1 && APK_CERT.equals(hex(MessageDigest.getInstance("SHA-256").digest(cert[0].toByteArray()))), "apk certificate mismatch");
            check(n.equals(cm.getActiveNetwork()), "active network changed");
            check(target.getPackageManager().getInstalledPackages(0).stream().noneMatch(p -> PKG.equals(p.packageName)), "unexpected preinstalled Files package");
            check(temp.delete(), "temporary cleanup failed");
            temp = null;
            result.putString("stream", "\nLUNA_REAL_ANDROID_BOUND_RANGE_AND_PUBLIC_FILE_CERT=PASS\n");
            finish(-1, result);
        } catch (Throwable err) {
            Throwable cause = err instanceof InvocationTargetException && err.getCause()!=null ? err.getCause() : err;
            // Do not log redirect locations or URLs.
            String msg = cause instanceof AssertionError ? ": " + cause.getMessage() : "";
            result.putString("stream", "\nQA stopped at " + cause.getClass().getName() + msg + "\n");
            finish(0, result);
        } finally {
            if (temp != null) temp.delete();
        }
    }

    private static void verifySource(Object src, long offset) throws Exception {
        check((Long)get(src,"getStart")==offset && (Long)get(src,"getEndExclusive")==TOTAL
              && (Long)get(src,"getTotal")==TOTAL, "server did not preserve the requested range");
    }

    private static void copyExact(InputStream in, FileOutputStream out, MessageDigest dig, long remaining) throws Exception {
        byte[] buf = new byte[65536];
        while (remaining > 0) {
            int read = in.read(buf, 0, (int)Math.min(remaining,buf.length));
            if (read <= 0) throw new EOFException("public asset interrupted");
            out.write(buf,0,read);
            dig.update(buf,0,read);
            remaining-=read;
        }
    }

    private static Object get(Object target, String name) throws Exception { return call(target,name,new Class<?>[0]); }
    private static Object call(Object target, String name, Class<?>[] sig, Object... args) throws Exception {
        Method method=target.getClass().getDeclaredMethod(name,sig);
        method.setAccessible(true);
        return method.invoke(target,args);
    }
    private static void check(boolean ok,String message) { if (!ok) throw new AssertionError(message); }
    private static String hex(byte[] data) {
        StringBuilder s=new StringBuilder(data.length*2);
        for (byte b : data) s.append(Character.forDigit((b & 255) >>> 4,16)).append(Character.forDigit(b & 15,16));
        return s.toString();
    }
}
