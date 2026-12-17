package org.luna.autonoma;

import android.content.ContentResolver;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.ImageDecoder;
import android.graphics.pdf.PdfRenderer;
import android.graphics.pdf.content.PdfPageTextContent;
import android.net.Uri;
import android.os.Looper;
import android.os.ParcelFileDescriptor;

import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

final class LocalMedia {
    private static final int MAX_BYTES = 8 * 1024 * 1024;
    private static final int MAX_PDF_PAGES = 8;
    private static final int MAX_CHARS = 2400; // UTF-16 units, no split surrogate pair.
    private static final int MAX_IMAGE_SIDE = 1600;
    private static final long MAX_INPUT_PIXELS = 64_000_000L;
    private static final Semaphore OCR_SLOT = new Semaphore(1);

    static final class ReadResult {
        final String text;
        final boolean clipped;

        private ReadResult(String text, boolean clipped) {
            this.text = text;
            this.clipped = clipped;
        }
    }

    private LocalMedia() {}

    // For documents explicitly picked and trusted by the user. An arbitrary downloaded
    // PDF should instead be parsed in an isolated Android service.
    static ReadResult readPdf(Context context, Uri uri) throws IOException {
        ensureWorker();
        File file = copyLocal(context, uri, ".pdf", true);
        try {
            return pdf(file);
        } catch (SecurityException ex) {
            throw new IOException("El PDF está protegido o no se puede abrir.");
        } catch (IllegalArgumentException | IllegalStateException ex) {
            throw new IOException("El PDF no se pudo leer.");
        } finally {
            Files.deleteIfExists(file.toPath());
        }
    }

    static ReadResult readImage(Context context, Uri uri) throws IOException {
        ensureWorker();
        File file = copyLocal(context, uri, ".image", false);
        try {
            Bitmap bitmap = ImageDecoder.decodeBitmap(ImageDecoder.createSource(file),
                    (decoder, info, source) -> {
                        int w = info.getSize().getWidth();
                        int h = info.getSize().getHeight();
                        if (!validDimensions(w, h)) throw new IllegalArgumentException();
                        int[] size = scaledSize(w, h);
                        decoder.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
                        decoder.setTargetSize(size[0], size[1]);
                    });
            return recognizeOwned(bitmap);
        } catch (IllegalArgumentException ex) {
            throw new IOException("La imagen no es compatible o es demasiado grande.");
        } finally {
            Files.deleteIfExists(file.toPath());
        }
    }

    // Intended for a user-approved camera thumbnail. Never recycles the caller's bitmap.
    static ReadResult readBitmap(Bitmap source) throws IOException {
        ensureWorker();
        if (source == null || source.isRecycled() ||
                !validDimensions(source.getWidth(), source.getHeight())) {
            throw new IOException("No hay una imagen compatible de la cámara.");
        }
        Bitmap owned = null;
        try {
            int[] size = scaledSize(source.getWidth(), source.getHeight());
            if (source.getConfig() == Bitmap.Config.HARDWARE) {
                // Refuse rather than allocate a full-resolution software duplicate.
                throw new IOException("La imagen necesita pasar por el selector de fotos.");
            }
            if (size[0] == source.getWidth() && size[1] == source.getHeight()) {
                owned = source.copy(Bitmap.Config.ARGB_8888, false);
            } else {
                owned = Bitmap.createScaledBitmap(source, size[0], size[1], true);
            }
            if (owned == null || owned == source) throw new IOException("No se pudo preparar la imagen.");
        } catch (IllegalArgumentException ex) {
            throw new IOException("No se pudo preparar la imagen.");
        }
        return recognizeOwned(owned);
    }

    private static boolean validDimensions(int w, int h) {
        return w > 0 && h > 0 && (long) w * h <= MAX_INPUT_PIXELS;
    }

    private static int[] scaledSize(int w, int h) {
        double ratio = Math.min(1.0, MAX_IMAGE_SIDE / (double) Math.max(w, h));
        return new int[]{Math.max(1, (int) Math.round(w * ratio)),
                Math.max(1, (int) Math.round(h * ratio))};
    }

    private static ReadResult pdf(File file) throws IOException {
        ParcelFileDescriptor fd = ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY);
        try {
            PdfRenderer renderer = new PdfRenderer(fd);
            fd = null; // PdfRenderer owns the descriptor on success.
            try (PdfRenderer owned = renderer) {
                StringBuilder out = new StringBuilder();
                int count = owned.getPageCount();
                boolean clipped = count > MAX_PDF_PAGES;
                for (int i = 0; i < Math.min(count, MAX_PDF_PAGES); i++) {
                    try (PdfRenderer.Page page = owned.openPage(i)) {
                        for (PdfPageTextContent part : page.getTextContents()) {
                            if (append(out, part.getText())) {
                                return new ReadResult(out.toString().strip(), true);
                            }
                        }
                    }
                }
                String result = out.toString().strip();
                if (result.isEmpty()) {
                    throw new IOException("No se encontró texto en las páginas revisadas. "
                            + "Las páginas escaneadas no se leen como PDF.");
                }
                return new ReadResult(result, clipped);
            }
        } finally {
            if (fd != null) fd.close();
        }
    }

    private static ReadResult recognizeOwned(Bitmap owned) throws IOException {
        if (!OCR_SLOT.tryAcquire()) {
            owned.recycle();
            throw new IOException("El lector de imágenes sigue ocupado.");
        }
        TextRecognizer recognizer = null;
        boolean releaseInCallback = false;
        try {
            recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
            TextRecognizer finalRecognizer = recognizer;
            Task<Text> pending = recognizer.process(InputImage.fromBitmap(owned, 0));
            pending.addOnCompleteListener(Runnable::run, ignored -> release(finalRecognizer, owned));
            // If awaiting times out, retain the input and the slot until the native task ends.
            releaseInCallback = true;
            String value = Tasks.await(pending, 20, TimeUnit.SECONDS).getText().strip();
            if (value.isEmpty()) throw new IOException("No se detectó texto en la imagen.");
            StringBuilder out = new StringBuilder();
            boolean clipped = append(out, value);
            return new ReadResult(out.toString(), clipped);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IOException("Lectura de imagen interrumpida.");
        } catch (ExecutionException | TimeoutException | RuntimeException ex) {
            throw new IOException("El reconocimiento local no terminó correctamente.");
        } finally {
            if (!releaseInCallback) release(recognizer, owned);
        }
    }

    private static void release(TextRecognizer recognizer, Bitmap owned) {
        try {
            if (recognizer != null) recognizer.close();
        } finally {
            try { owned.recycle(); } finally { OCR_SLOT.release(); }
        }
    }

    private static boolean append(StringBuilder out, String part) {
        if (part == null || part.isBlank()) return false;
        if (out.length() != 0 && out.length() < MAX_CHARS) out.append('\n');
        int available = MAX_CHARS - out.length();
        if (part.length() <= available) {
            out.append(part);
            return false;
        }
        if (available > 0 && Character.isHighSurrogate(part.charAt(available - 1))) available--;
        out.append(part, 0, available);
        return true;
    }

    private static File copyLocal(Context context, Uri uri, String suffix, boolean pdf) throws IOException {
        if (uri == null || !ContentResolver.SCHEME_CONTENT.equals(uri.getScheme())) {
            throw new IOException("Usa el selector de archivos de Android.");
        }
        File file = File.createTempFile("luna_media_", suffix, context.getCacheDir());
        boolean ok = false;
        try {
            copyBytes(context, uri, file, pdf);
            ok = true;
            return file;
        } catch (SecurityException ex) {
            throw new IOException("Android no concedió acceso a este archivo.");
        } finally {
            if (!ok) Files.deleteIfExists(file.toPath());
        }
    }

    private static void copyBytes(Context context, Uri uri, File file, boolean pdf) throws IOException {
        try (InputStream source = context.getContentResolver().openInputStream(uri);
                FileOutputStream dest = new FileOutputStream(file)) {
            if (source == null) throw new IOException("No se pudo abrir el archivo.");
            if (pdf) {
                byte[] header = source.readNBytes(5);
                if (header.length != 5 || header[0] != '%' || header[1] != 'P' ||
                        header[2] != 'D' || header[3] != 'F' || header[4] != '-') {
                    throw new IOException("Este archivo no tiene una cabecera PDF válida.");
                }
                dest.write(header);
            }
            long count = pdf ? 5 : 0;
            byte[] buffer = new byte[16384];
            for (int length; (length = source.read(buffer)) != -1; ) {
                if (length == 0) throw new IOException("No se pudo leer el archivo.");
                count += length;
                if (count > MAX_BYTES) throw new IOException("El archivo supera el límite de 8 MB.");
                dest.write(buffer, 0, length);
            }
            if (count == 0) throw new IOException("El archivo está vacío.");
        }
    }

    private static void ensureWorker() {
        if (Looper.myLooper() == Looper.getMainLooper()) {
            throw new IllegalStateException("Media extraction must run on a worker thread");
        }
    }
}
