package com.example.arkreader;

import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import com.bookboo.packages.ARSDKReadingController;
import com.bookboo.packages.BookPackageClient;

import org.json.JSONException;
import org.json.JSONObject;

public final class ReadingHooks {
    private final Handler main = new Handler(Looper.getMainLooper());
    private String requestId;
    private boolean bookReady;

    public boolean isBookReady() { return bookReady; }

    public String prepare(BookPackageClient client, String bookId) {
        bookReady = false;
        BookPackageClient.Preparation task = client.prepareTask();
        task.completion().whenComplete((json, failure) -> main.post(() -> {
            if (failure != null) {
                Log.w("ARHost", "Prepare task failed");
                return;
            }
            try {
                JSONObject book = new JSONObject(json).getJSONObject("books").getJSONObject(bookId);
                bookReady = "ready".equals(book.optString("state"));
                if (bookReady) {
                    Log.i("ARHost", "Book ready: " + book.optString("revision"));
                } else {
                    Log.w("ARHost", book.optString("state") + ": " + book.optString("error"));
                }
            } catch (JSONException invalid) {
                Log.w("ARHost", "Invalid preparation receipt");
            }
        }));
        return task.taskId;
    }

    public void open(BookPackageClient book, ARSDKReadingController reader, String profile) {
        if (!bookReady || requestId != null) return;
        String accepted = reader.openBook(book, profile);
        if (accepted != null) requestId = accepted;
    }

    public void close(ARSDKReadingController reader) {
        if (requestId != null) reader.close(requestId);
    }

    public void onReadingEvent(JSONObject event) {
        String phase = event.optString("phase");
        String id = event.optString("requestId");
        if ("openRejected".equals(phase)) {
            Log.w("ARHost", "Open rejected: " + event.optString("reason"));
            return;
        }
        // The first callback may run before openBook returns.
        if ("acquiring".equals(phase) && !id.isEmpty() && requestId == null) {
            requestId = id;
        }
        if (!id.equals(requestId)) return;
        Log.i("ARHost", "Reading phase: " + phase);
        if (event.optBoolean("terminal")) requestId = null;
    }
}
