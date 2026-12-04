package com.medibook;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

public class ApiClient {

    public static class ApiResponse {
        public final int statusCode;
        public final String body;

        public ApiResponse(int statusCode, String body) {
            this.statusCode = statusCode;
            this.body = body;
        }
    }

    public static ApiResponse sendRequest(String method, String targetUrl, String jsonBody) throws IOException {
        URL url = new URL(targetUrl);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod(method);
        conn.setConnectTimeout(10000);
        conn.setReadTimeout(15000);
        conn.setRequestProperty("Accept", "application/json");

        if (jsonBody != null) {
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json; charset=UTF-8");
            byte[] out = jsonBody.getBytes(StandardCharsets.UTF_8);
            try (OutputStream os = conn.getOutputStream()) {
                os.write(out);
            }
        }

        int status = conn.getResponseCode();
        InputStream stream = (status >= 200 && status < 400) ? conn.getInputStream() : conn.getErrorStream();
        String responseBody = "";
        if (stream != null) {
            responseBody = new String(stream.readAllBytes(), StandardCharsets.UTF_8);
            stream.close();
        }
        conn.disconnect();
        return new ApiResponse(status, responseBody);
    }

    public static ApiResponse get(String targetUrl) throws IOException {
        return sendRequest("GET", targetUrl, null);
    }

    public static ApiResponse postJson(String targetUrl, String jsonPayload) throws IOException {
        return sendRequest("POST", targetUrl, jsonPayload);
    }

    public static ApiResponse putJson(String targetUrl, String jsonPayload) throws IOException {
        return sendRequest("PUT", targetUrl, jsonPayload);
    }
}