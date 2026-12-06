package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@WebServlet("/book")
public class BookAppointmentServlet extends HttpServlet {
    private static final String BILLING = AppConfig.url("billing") + "/api/billing/quote";
    private static final String SLOTS = AppConfig.url("doctor") + "/api/slots/";
    private static final String BOOKING = AppConfig.url("appointment") + "/api/appointments/book";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }
        String doctorId = req.getParameter("doctorId"), slotId = req.getParameter("slotId");
        if (!positiveId(doctorId) || !positiveId(slotId)) {
            showError(req, resp, "Choose a valid doctor and slot.");
            return;
        }
        try {
            ApiClient.ApiResponse slot = ApiClient.sendRequest("GET", SLOTS + slotId, null);
            if (slot.statusCode == 404) {
                showError(req, resp, "That slot does not exist.");
                return;
            }
            if (slot.statusCode == 200 && !"AVAILABLE".equals(value(slot.body, "status"))) {
                showError(req, resp, "Sorry, that slot has just been booked. Please choose another one.");
                return;
            }
            ApiClient.ApiResponse quote = ApiClient.postJson(BILLING,
                    "{\"patient_id\":" + session.getAttribute("patientId") + ",\"doctor_id\":" + doctorId + "}");
            if (quote.statusCode != 200) {
                showError(req, resp, errorMessage(quote.body, "Could not calculate the price."));
                return;
            }
            req.setAttribute("doctorId", doctorId);
            req.setAttribute("slotId", slotId);
            req.setAttribute("quote", quote.body);
            req.setAttribute("consultationFee", moneyValue(quote.body, "consultation_fee"));
            req.setAttribute("loyaltyDiscount", moneyValue(quote.body, "loyalty_discount"));
            req.setAttribute("insuranceCovered", moneyValue(quote.body, "insurance_covered"));
            req.setAttribute("bookingFee", moneyValue(quote.body, "booking_fee"));
            req.setAttribute("total", moneyValue(quote.body, "total"));
            req.getRequestDispatcher("/book.jsp").forward(req, resp);
        } catch (IOException ex) {
            showError(req, resp, "Billing service is temporarily unavailable. Please try again.");
        }
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }
        String doctorId = req.getParameter("doctorId"), slotId = req.getParameter("slotId");
        String reason = req.getParameter("reason");
        if (!positiveId(doctorId) || !positiveId(slotId) || reason == null || reason.trim().isEmpty()) {
            showError(req, resp, "A valid doctor, slot, and reason are required.");
            return;
        }
        String body = "{\"patient_id\":" + session.getAttribute("patientId") + ",\"doctor_id\":" + doctorId
                + ",\"slot_id\":" + slotId + ",\"reason\":\"" + escapeJson(reason.trim()) + "\"}";
        try {
            ApiClient.ApiResponse result = ApiClient.postJson(BOOKING, body);
            if (result.statusCode != 201) {
                showError(req, resp, errorMessage(result.body, "Booking failed (HTTP " + result.statusCode + ")."));
                return;
            }
            req.setAttribute("appointmentId", value(result.body, "appointment_id"));
            req.setAttribute("doctorName", value(result.body, "name"));
            req.setAttribute("room", value(result.body, "room"));
            req.setAttribute("slotDate", value(result.body, "slot_date"));
            req.setAttribute("startTime", value(result.body, "start_time"));
            req.setAttribute("total", moneyValue(result.body, "total"));
            req.setAttribute("insuranceCovered", moneyValue(result.body, "insurance_covered"));
            req.setAttribute("bookingFee", moneyValue(result.body, "booking_fee"));
            req.setAttribute("notification", value(result.body, "notification"));
            req.getRequestDispatcher("/confirmation.jsp").forward(req, resp);
        } catch (IOException ex) {
            showError(req, resp, "Appointment service is temporarily unavailable. Please try again.");
        }
    }

    private boolean positiveId(String value) { return value != null && value.matches("[1-9][0-9]*"); }

    private String value(String json, String key) {
        Matcher m = Pattern.compile("\\\"" + Pattern.quote(key) + "\\\"\\s*:\\s*(?:\\\"([^\\\"]*)\\\"|([^,}]+))").matcher(json == null ? "" : json);
        return m.find() ? (m.group(1) != null ? m.group(1) : m.group(2).trim()) : "";
    }

    private String moneyValue(String json, String key) {
        try { return String.format(Locale.US, "%.2f", Double.parseDouble(value(json, key))); }
        catch (NumberFormatException ex) { return "0.00"; }
    }

    private String errorMessage(String json, String fallback) {
        String message = value(json, "message");
        return message.isEmpty() ? fallback : message;
    }

    private String escapeJson(String value) {
        return value.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n").replace("\r", "\\r");
    }

    private void showError(HttpServletRequest req, HttpServletResponse resp, String message) throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
