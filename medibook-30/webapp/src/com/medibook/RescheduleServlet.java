package com.medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** F2: move one of my CONFIRMED appointments to another free slot of the same doctor. */
@WebServlet("/reschedule")
public class RescheduleServlet extends HttpServlet {

    private static final String DOCTORS_URL = AppConfig.url("doctor") + "/api/doctors/";
    private static final String SLOT_URL = AppConfig.url("doctor") + "/api/slots/";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");
        if (!loggedIn(req, resp)) {
            return;
        }
        String appointmentId = req.getParameter("appointmentId");
        if (!Appointments.validId(appointmentId)) {
            Appointments.fail(req, resp, HttpServletResponse.SC_BAD_REQUEST, "Invalid appointment ID.");
            return;
        }
        JsonObject appointment = Appointments.loadOwned(req, resp, appointmentId);
        if (appointment == null) {
            return;
        }
        if (!"CONFIRMED".equals(Json.text(appointment, "status"))) {
            Appointments.fail(req, resp, HttpServletResponse.SC_CONFLICT, "Only confirmed appointments can be rescheduled.");
            return;
        }

        String doctorId = Json.text(appointment, "doctor_id");
        String currentSlotId = Json.text(appointment, "slot_id");
        try {
            ApiClient.ApiResponse doctor = ApiClient.get(DOCTORS_URL + doctorId);
            ApiClient.ApiResponse slots = ApiClient.get(DOCTORS_URL + doctorId + "/slots");
            ApiClient.ApiResponse current = ApiClient.get(SLOT_URL + currentSlotId);
            if (doctor.statusCode != 200 || slots.statusCode != 200) {
                int status = Math.max(doctor.statusCode, slots.statusCode);
                Appointments.fail(req, resp, status, Json.errorMessage(status >= 500 ? slots.body : doctor.body,
                        Appointments.SERVICE_DOWN));
                return;
            }
            List<Map<String, String>> free = new ArrayList<>();
            for (Map<String, String> slot : DoctorsServlet.parseJsonObjects(slots.body)) {
                if (!currentSlotId.equals(slot.get("slot_id"))) {
                    free.add(slot);
                }
            }
            JsonObject currentSlot = Json.object(current.body);
            req.setAttribute("appointmentId", appointmentId);
            req.setAttribute("doctorName", Json.text(Json.object(doctor.body), "name"));
            req.setAttribute("currentWhen", Json.text(currentSlot, "slot_date") + " at " + Json.text(currentSlot, "start_time"));
            req.setAttribute("freeSlots", free);
            req.getRequestDispatcher("/reschedule.jsp").forward(req, resp);
        } catch (IOException ex) {
            Appointments.fail(req, resp, HttpServletResponse.SC_SERVICE_UNAVAILABLE, Appointments.SERVICE_DOWN);
        }
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");
        if (!loggedIn(req, resp)) {
            return;
        }
        String appointmentId = req.getParameter("appointmentId");
        String newSlotId = req.getParameter("newSlotId");
        if (!Appointments.validId(appointmentId) || !Appointments.validId(newSlotId)) {
            Appointments.fail(req, resp, HttpServletResponse.SC_BAD_REQUEST, "Choose a new time slot.");
            return;
        }
        if (Appointments.loadOwned(req, resp, appointmentId) == null) {
            return;
        }
        JsonObject body = new JsonObject();
        body.addProperty("new_slot_id", Long.parseLong(newSlotId));
        try {
            ApiClient.ApiResponse result = ApiClient.putJson(Appointments.URL + appointmentId + "/reschedule", body.toString());
            if (result.statusCode != 200) {
                String fallback = result.statusCode >= 500 ? Appointments.SERVICE_DOWN
                        : "Could not reschedule (HTTP " + result.statusCode + ").";
                Appointments.fail(req, resp, result.statusCode, Json.errorMessage(result.body, fallback));
                return;
            }
            resp.sendRedirect(req.getContextPath() + "/my-appointments?rescheduled=1");
        } catch (IOException ex) {
            Appointments.fail(req, resp, HttpServletResponse.SC_SERVICE_UNAVAILABLE, Appointments.SERVICE_DOWN);
        }
    }

    private boolean loggedIn(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        if (req.getSession(false) == null || req.getSession(false).getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return false;
        }
        return true;
    }
}
