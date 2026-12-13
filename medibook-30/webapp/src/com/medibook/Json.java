package com.medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import java.util.Locale;

/** Small null-safe helpers around Gson. A missing or malformed value becomes "" (or "0.00" for money). */
final class Json {
    private Json() {}

    static JsonElement parse(String body) {
        try {
            return JsonParser.parseString(body == null ? "" : body);
        } catch (JsonParseException ex) {
            return new JsonObject();
        }
    }

    static JsonObject object(String body) {
        JsonElement e = parse(body);
        return e.isJsonObject() ? e.getAsJsonObject() : new JsonObject();
    }

    static JsonObject child(JsonObject parent, String key) {
        JsonElement e = parent.get(key);
        return e != null && e.isJsonObject() ? e.getAsJsonObject() : new JsonObject();
    }

    static String text(JsonObject parent, String key) {
        JsonElement e = parent.get(key);
        return e != null && e.isJsonPrimitive() ? e.getAsString() : "";
    }

    static String money(JsonObject parent, String key) {
        try {
            return String.format(Locale.US, "%.2f", Double.parseDouble(text(parent, key)));
        } catch (NumberFormatException ex) {
            return "0.00";
        }
    }

    /** The message of the standard {"error":{"code","message"}} body. */
    static String errorMessage(String body, String fallback) {
        String message = text(child(object(body), "error"), "message");
        return message.isEmpty() ? fallback : message;
    }
}
