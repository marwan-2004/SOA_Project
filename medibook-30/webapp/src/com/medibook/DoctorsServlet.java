package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@WebServlet("/doctors")
public class DoctorsServlet extends HttpServlet {

    private static final String DOCTORS_BASE_URL = AppConfig.url("doctor") + "/api/doctors";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        if (req.getSession(false) == null || req.getSession(false).getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        String specialty = req.getParameter("specialty");

        String doctorsUrl = DOCTORS_BASE_URL;
        if (specialty != null && !specialty.trim().isEmpty()) {
            doctorsUrl += "?specialty=" + URLEncoder.encode(specialty.trim(), StandardCharsets.UTF_8);
        }

        try {
            ApiClient.ApiResponse docResp = ApiClient.get(doctorsUrl);
            if (docResp.statusCode != 200) {
                resp.setStatus(docResp.statusCode);
                req.setAttribute("errorMessage", docResp.statusCode >= 500
                        ? "The doctor service is temporarily unavailable. Please try again later."
                        : extractJsonValue(docResp.body, "message"));
                if (req.getAttribute("errorMessage") == null) {
                    req.setAttribute("errorMessage", "Could not load doctors (HTTP " + docResp.statusCode + ").");
                }
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
                return;
            }
            req.setAttribute("doctors", parseJsonObjects(docResp.body));
        } catch (IOException ex) {
            resp.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            req.setAttribute("errorMessage", "The doctor service is unavailable. Please try again later.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
            return;
        }

        req.setAttribute("specialty", specialty != null ? specialty.trim() : "");
        req.getRequestDispatcher("/doctors.jsp").forward(req, resp);
    }

    static List<Map<String, String>> parseJsonObjects(String jsonArray) {
        List<Map<String, String>> result = new ArrayList<>();
        if (jsonArray == null) {
            return result;
        }
        Matcher objMatcher = Pattern.compile("\\{[^{}]*\\}").matcher(jsonArray);
        while (objMatcher.find()) {
            String objText = objMatcher.group();
            Map<String, String> map = new HashMap<>();
            Matcher fieldMatcher = Pattern.compile("\"([^\"]+)\"\\s*:\\s*(\"([^\"]*)\"|(-?\\d+(?:\\.\\d+)?)|true|false|null)")
                    .matcher(objText);
            while (fieldMatcher.find()) {
                String key = fieldMatcher.group(1);
                String val;
                if (fieldMatcher.group(3) != null) {
                    val = fieldMatcher.group(3);
                } else if (fieldMatcher.group(4) != null) {
                    val = fieldMatcher.group(4);
                } else {
                    String raw = fieldMatcher.group(2);
                    val = "null".equals(raw) ? "" : raw;
                }
                map.put(key, val);
            }
            if (!map.isEmpty()) {
                result.add(map);
            }
        }
        return result;
    }

    static String extractJsonValue(String json, String key) {
        if (json == null || key == null) {
            return null;
        }
        Matcher m = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\"([^\"]*)\"").matcher(json);
        return m.find() ? m.group(1) : null;
    }
}