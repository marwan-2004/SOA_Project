package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    private static final String LOGIN_URL = AppConfig.url("patient") + "/api/patients/login";

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        String email = req.getParameter("email");
        String password = req.getParameter("password");

        if (email == null || email.trim().isEmpty() || password == null || password.isEmpty()) {
            req.setAttribute("error", "Email and password are required.");
            req.getRequestDispatcher("/login.jsp").forward(req, resp);
            return;
        }

        String jsonPayload = "{"
                + "\"email\":\"" + escapeJson(email.trim()) + "\","
                + "\"password\":\"" + escapeJson(password) + "\""
                + "}";

        try {
            ApiClient.ApiResponse apiResp = ApiClient.postJson(LOGIN_URL, jsonPayload);

            if (apiResp.statusCode == 200) {
                String patientId = extractJsonValue(apiResp.body, "patient_id");
                String patientName = extractJsonValue(apiResp.body, "name");

                HttpSession session = req.getSession(true);
                session.setAttribute("patientId", patientId);
                session.setAttribute("patientName", patientName);

                resp.sendRedirect(req.getContextPath() + "/index.jsp");
            } else {
                String message = extractJsonValue(apiResp.body, "message");
                if (message == null || message.isEmpty()) {
                    message = "Login failed (HTTP " + apiResp.statusCode + "): " + apiResp.body;
                }
                req.setAttribute("error", message);
                req.getRequestDispatcher("/login.jsp").forward(req, resp);
            }
        } catch (IOException ex) {
            req.setAttribute("error", "Patient service is unreachable: " + ex.getMessage());
            req.getRequestDispatcher("/login.jsp").forward(req, resp);
        }
    }

    private String escapeJson(String value) {
        if (value == null) {
            return "";
        }
        return value
                .replace("\\", "\\\\")
                .replace("\"", "\\\"")
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                .replace("\t", "\\t");
    }

    private String extractJsonValue(String json, String key) {
        if (json == null || key == null) {
            return null;
        }
        Pattern stringPattern = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\"([^\"]*)\"");
        Matcher stringMatcher = stringPattern.matcher(json);
        if (stringMatcher.find()) {
            return stringMatcher.group(1);
        }

        Pattern numberPattern = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?)");
        Matcher numberMatcher = numberPattern.matcher(json);
        if (numberMatcher.find()) {
            return numberMatcher.group(1);
        }
        return null;
    }
}