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

@WebServlet("/book")
public class BookAppointmentServlet extends HttpServlet {

    private static final String APPOINTMENTS_URL = "http://localhost:5001/api/appointments";

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        HttpSession session = req.getSession(false);
        String patientId = req.getParameter("patientId");
        if ((patientId == null || patientId.trim().isEmpty()) && session != null && session.getAttribute("patientId") != null) {
            patientId = String.valueOf(session.getAttribute("patientId"));
        }

        String doctorId = req.getParameter("doctorId");
        String slotId = req.getParameter("slotId");

        req.setAttribute("patientId", patientId != null ? patientId.trim() : "");
        req.setAttribute("doctorId", doctorId != null ? doctorId.trim() : "");
        req.setAttribute("slotId", slotId != null ? slotId.trim() : "");

        if (patientId == null || patientId.trim().isEmpty()
                || doctorId == null || doctorId.trim().isEmpty()
                || slotId == null || slotId.trim().isEmpty()) {
            req.setAttribute("error", "Patient ID, Doctor ID, and Slot ID are required.");
            req.getRequestDispatcher("/book.jsp").forward(req, resp);
            return;
        }

        String jsonPayload = "{"
                + "\"patient_id\":" + patientId.trim() + ","
                + "\"doctor_id\":" + doctorId.trim() + ","
                + "\"slot_id\":" + slotId.trim()
                + "}";

        try {
            ApiClient.ApiResponse apiResp = ApiClient.postJson(APPOINTMENTS_URL, jsonPayload);
            if (apiResp.statusCode == 200 || apiResp.statusCode == 201) {
                req.setAttribute("success", "Appointment booked successfully! Response: " + apiResp.body);
            } else {
                String msg = extractJsonValue(apiResp.body, "message");
                req.setAttribute("error", msg != null ? msg : "Booking failed (HTTP " + apiResp.statusCode + "): " + apiResp.body);
            }
        } catch (IOException ex) {
            req.setAttribute("error", "Appointment service is unreachable: " + ex.getMessage());
        }

        req.getRequestDispatcher("/book.jsp").forward(req, resp);
    }

    private String extractJsonValue(String json, String key) {
        if (json == null || key == null) {
            return null;
        }
        Matcher m = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\"([^\"]*)\"").matcher(json);
        return m.find() ? m.group(1) : null;
    }
}