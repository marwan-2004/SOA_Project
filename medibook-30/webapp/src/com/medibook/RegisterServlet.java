package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        String name = req.getParameter("name");
        String email = req.getParameter("email");
        String phone = req.getParameter("phone");
        String password = req.getParameter("password");
        String planCode = req.getParameter("insurance_plan_code");

        StringBuilder json = new StringBuilder();
        json.append("{");
        json.append("\"name\":").append(toJsonString(name)).append(",");
        json.append("\"email\":").append(toJsonString(email)).append(",");
        json.append("\"phone\":").append(toJsonString(phone)).append(",");
        json.append("\"password\":").append(toJsonString(password));
        if (planCode != null && !planCode.trim().isEmpty()) {
            json.append(",\"insurance_plan_code\":").append(toJsonString(planCode.trim().toUpperCase()));
        }
        json.append("}");

        try {
            ApiClient.ApiResponse res = ApiClient.sendRequest(
                "POST",
                AppConfig.url("patient") + "/api/patients/register",
                json.toString()
            );
            if (res.statusCode == 201) {
                req.setAttribute("success", "Registered successfully! Welcome, " + jsonValue(res.body, "name")
                        + " (Patient ID: " + jsonValue(res.body, "patient_id") + ").");
            } else {
                String msg = jsonValue(res.body, "message");
                req.setAttribute("error", msg.isEmpty() ? "Registration failed (HTTP " + res.statusCode + ")." : msg);
            }
        } catch (IOException e) {
            req.setAttribute("error", "Patient service is unreachable: " + e.getMessage());
        }

        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    private String jsonValue(String json, String key) {
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("\"" + java.util.regex.Pattern.quote(key) + "\"\\s*:\\s*(?:\"((?:[^\"\\\\]|\\\\.)*)\"|([^,}\\s]+))")
                .matcher(json == null ? "" : json);
        return m.find() ? (m.group(1) != null ? m.group(1) : m.group(2)) : "";
    }

    private String toJsonString(String value) {
        if (value == null) return "null";
        String escaped = value.replace("\\", "\\\\").replace("\"", "\\\"");
        return "\"" + escaped + "\"";
    }
}