package org.alfonsmalci.luna;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import org.json.JSONArray;
import org.json.JSONObject;

final class Store extends SQLiteOpenHelper {
    Store(Context context) { super(context, "luna.sqlite", null, 1); }

    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE chats (id INTEGER PRIMARY KEY, title TEXT NOT NULL)");
        db.execSQL("CREATE TABLE messages (id INTEGER PRIMARY KEY, chat INTEGER NOT NULL REFERENCES chats(id) ON DELETE CASCADE, role TEXT NOT NULL, body TEXT NOT NULL)");
        db.execSQL("CREATE INDEX messages_chat ON messages(chat,id)");
        db.execSQL("CREATE TABLE memory (id INTEGER PRIMARY KEY, body TEXT NOT NULL)");
    }

    @Override public void onConfigure(SQLiteDatabase db) { db.setForeignKeyConstraintsEnabled(true); }

    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        throw new IllegalStateException("Versión de base de datos incompatible");
    }

    long create(String title) { return add(getWritableDatabase(), "chats", "title", title); }

    private static long add(SQLiteDatabase db, String table, String key, String value) {
        ContentValues row = new ContentValues();
        row.put(key, value);
        return db.insertOrThrow(table, null, row);
    }

    void message(long chat, String role, String body) { message(getWritableDatabase(), chat, role, body); }

    private static void message(SQLiteDatabase db, long chat, String role, String body) {
        ContentValues row = new ContentValues();
        row.put("chat", chat);
        row.put("role", role);
        row.put("body", body);
        db.insertOrThrow("messages", null, row);
    }

    void remember(String body) { add(getWritableDatabase(), "memory", "body", body); }

    void remove(String table, long id) {
        getWritableDatabase().delete(table, "id=?", new String[]{Long.toString(id)});
    }

    Cursor chats() { return getReadableDatabase().rawQuery("SELECT id,title FROM chats ORDER BY id DESC", null); }

    Cursor notes() { return getReadableDatabase().rawQuery("SELECT id,body FROM memory ORDER BY id DESC", null); }

    Cursor messages(long chat, int limit) {
        return getReadableDatabase().rawQuery(
            "SELECT role,body FROM (SELECT id,role,body FROM messages WHERE chat=? ORDER BY id DESC LIMIT ?) ORDER BY id",
            new String[]{Long.toString(chat), Integer.toString(limit)});
    }

    String context(long chat) {
        StringBuilder context = new StringBuilder();
        try (Cursor cursor = notes()) {
            for (int i = 0; i < 3 && cursor.moveToNext(); i++) {
                context.append("Memoria: ").append(shorten(cursor.getString(1), 200)).append('\n');
            }
        }
        try (Cursor cursor = messages(chat, 4)) {
            while (cursor.moveToNext()) {
                context.append(cursor.getString(0)).append(": ").append(shorten(cursor.getString(1), 400)).append('\n');
            }
        }
        return context.toString();
    }

    static String shorten(String text, int length) {
        return text.length() <= length ? text : text.substring(0, text.offsetByCodePoints(0,
            Math.min(length, text.codePointCount(0, text.length())))) + "…";
    }

    JSONObject backup() throws Exception {
        SQLiteDatabase db = getReadableDatabase();
        db.beginTransactionNonExclusive();
        try {
            JSONArray conversations = new JSONArray();
            try (Cursor cursor = chats()) {
                while (cursor.moveToNext()) {
                    JSONArray entries = new JSONArray();
                    try (Cursor history = messages(cursor.getLong(0), Integer.MAX_VALUE)) {
                        while (history.moveToNext()) {
                            entries.put(new JSONObject().put("role", history.getString(0)).put("body", history.getString(1)));
                        }
                    }
                    conversations.put(new JSONObject().put("title", cursor.getString(1)).put("messages", entries));
                }
            }
            JSONArray memory = new JSONArray();
            try (Cursor cursor = notes()) {
                while (cursor.moveToNext()) memory.put(cursor.getString(1));
            }
            JSONObject result = new JSONObject().put("version", 1).put("chats", conversations).put("memory", memory);
            db.setTransactionSuccessful();
            return result;
        } finally { db.endTransaction(); }
    }

    void restore(JSONObject backup) throws Exception {
        if (backup.getInt("version") != 1) throw new IllegalArgumentException("Versión de copia incompatible.");
        JSONArray conversations = backup.getJSONArray("chats");
        JSONArray memory = backup.getJSONArray("memory");
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            for (int i = conversations.length() - 1; i >= 0; i--) {
                JSONObject chat = conversations.getJSONObject(i);
                long id = add(db, "chats", "title", chat.getString("title"));
                JSONArray entries = chat.getJSONArray("messages");
                for (int j = 0; j < entries.length(); j++) {
                    JSONObject entry = entries.getJSONObject(j);
                    String role = entry.getString("role");
                    if (!role.equals("Tú") && !role.equals("Luna") && !role.equals("Herramienta")) {
                        throw new IllegalArgumentException("Rol inválido en la copia.");
                    }
                    message(db, id, role, entry.getString("body"));
                }
            }
            for (int i = memory.length() - 1; i >= 0; i--) add(db, "memory", "body", memory.getString(i));
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
    }
}
