package org.luna.autonoma;

import android.database.DatabaseErrorHandler;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteDatabaseCorruptException;
import java.io.File;

/** Report corruption without using Android's default file-deleting handler. */
final class SQLitePreservation {
    private SQLitePreservation() {}

    // Throw before Android's corruption path can retry opening or creating a file.
    static final DatabaseErrorHandler FAIL = ignored -> {
        throw new SQLiteDatabaseCorruptException("La base de datos se conservó para su recuperación");
    };

    static SQLiteDatabase openReadOnly(File file) {
        return SQLiteDatabase.openDatabase(file.getPath(), null, SQLiteDatabase.OPEN_READONLY, FAIL);
    }

    static SQLiteDatabase openForWriters(File file) {
        return SQLiteDatabase.openOrCreateDatabase(file.getPath(), null, FAIL);
    }
}
