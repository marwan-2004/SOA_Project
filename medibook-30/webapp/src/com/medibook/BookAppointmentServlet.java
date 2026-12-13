package com.medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;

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
            if (slot.statusCode == 200 && !"AVAILABLE".equals(Json.text(Json.object(slot.body), "status"))) {
                showError(req, resp, "Sorry, that slot has just been booked. Please choose another one.");
                return;
            }
            JsonObject quoteRequest = new JsonObject();
            quoteRequest.addProperty("patient_id", patientId(session));
            quoteRequest.addProperty("doctor_id", Long.parseLong(doctorId));
            ApiClient.ApiResponse quote = ApiClient.postJson(BILLING, quoteRequest.toString());
            if (quote.statusCode != 200) {
                showError(req, resp, Json.errorMessage(quote.body, "Could not calculate the price."));
                return;
            }
            req.setAttribute("doctorId", doctorId);
            req.setAttribute("slotId", slotId);
            JsonObject price = Json.object(quote.body);
            req.setAttribute("consultationFee", Json.money(price, "consultation_fee"));
            req.setAttribute("loyaltyDiscount", Json.money(price, "loyalty_discount"));
            req.setAttribute("insuranceCovered", Json.money(price, "insurance_covered"));
            req.setAttribute("bookingFee", Json.money(price, "booking_fee"));
            req.setAttribute("total", Json.money(price, "total"));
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
        JsonObject booking = new JsonObject();
        booking.addProperty("patient_id", patientId(session));
        booking.addProperty("doctor_id", Long.parseLong(doctorId));
        booking.addProperty("slot_id", Long.parseLong(slotId));
        booking.addProperty("reason", reason.trim());
        try {
            ApiClient.ApiResponse result = ApiClient.postJson(BOOKING, booking.toString());
            if (result.statusCode != 201) {
                showError(req, resp, Json.errorMessage(result.body, "Booking failed (HTTP " + result.statusCode + ")."));
                return;
            }
            JsonObject reply = Json.object(result.body);
            JsonObject doctor = Json.child(reply, "doctor");
            JsonObject slot = Json.child(reply, "slot");
            JsonObject invoice = Json.child(reply, "invoice");
            req.setAttribute("appointmentId", Json.text(reply, "appointment_id"));
            req.setAttribute("doctorName", Json.text(doctor, "name"));
            req.setAttribute("room", Json.text(doctor, "room"));
            req.setAttribute("slotDate", Json.text(slot, "slot_date"));
            req.setAttribute("startTime", Json.text(slot, "start_time"));
            req.setAttribute("total", Json.money(invoice, "total"));
            req.setAttribute("insuranceCovered", Json.money(invoice, "insurance_covered"));
            req.setAttribute("bookingFee", Json.money(invoice, "booking_fee"));
            req.setAttribute("notification", Json.text(reply, "notification"));
            req.getRequestDispatcher("/confirmation.jsp").forward(req, resp);
        } catch (IOException ex) {
            showError(req, resp, "Appointment service is temporarily unavailable. Please try again.");
        }
    }

    private boolean positiveId(String value) { return value != null && value.matches("[1-9][0-9]*"); }

    private long patientId(HttpSession session) {
        return Long.parseLong(String.valueOf(session.getAttribute("patientId")));
    }

    private void showError(HttpServletRequest req, HttpServletResponse resp, String message) throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
