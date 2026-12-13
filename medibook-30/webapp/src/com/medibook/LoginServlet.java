package com.medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;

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

        JsonObject credentials = new JsonObject();
        credentials.addProperty("email", email.trim());
        credentials.addProperty("password", password);
        try {
            ApiClient.ApiResponse apiResp = ApiClient.postJson(LOGIN_URL, credentials.toString());

            if (apiResp.statusCode == 200) {
                JsonObject patient = Json.object(apiResp.body);
                String patientId = Json.text(patient, "patient_id");
                String patientName = Json.text(patient, "name");

                HttpSession session = req.getSession(true);
                session.setAttribute("patientId", patientId);
                session.setAttribute("patientName", patientName);

                resp.sendRedirect(req.getContextPath() + "/index.jsp");
            } else {
                String message = Json.errorMessage(apiResp.body, "Login failed (HTTP " + apiResp.statusCode + ").");
                req.setAttribute("error", message);
                req.getRequestDispatcher("/login.jsp").forward(req, resp);
            }
        } catch (IOException ex) {
            req.setAttribute("error", "Patient service is unreachable: " + ex.getMessage());
            req.getRequestDispatcher("/login.jsp").forward(req, resp);
        }
    }
}
