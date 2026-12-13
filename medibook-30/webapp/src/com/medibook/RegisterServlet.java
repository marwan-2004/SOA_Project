package com.medibook;

import com.google.gson.JsonObject;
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

        JsonObject patient = new JsonObject();
        patient.addProperty("name", name);
        patient.addProperty("email", email);
        patient.addProperty("phone", phone);
        patient.addProperty("password", password);
        if (planCode != null && !planCode.trim().isEmpty()) {
            patient.addProperty("insurance_plan_code", planCode.trim().toUpperCase());
        }

        try {
            ApiClient.ApiResponse res = ApiClient.sendRequest(
                "POST",
                AppConfig.url("patient") + "/api/patients/register",
                patient.toString()
            );
            if (res.statusCode == 201) {
                JsonObject created = Json.object(res.body);
                req.setAttribute("success", "Registered successfully! Welcome, " + Json.text(created, "name")
                        + " (Patient ID: " + Json.text(created, "patient_id") + ").");
            } else {
                req.setAttribute("error", Json.errorMessage(res.body, "Registration failed (HTTP " + res.statusCode + ")."));
            }
        } catch (IOException e) {
            req.setAttribute("error", "Patient service is unreachable: " + e.getMessage());
        }

        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }
}
