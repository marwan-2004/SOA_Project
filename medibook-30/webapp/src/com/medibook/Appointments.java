package com.medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;

/** Shared helpers for the pages that act on one appointment (cancel, reschedule). */
final class Appointments {
    static final String URL = AppConfig.url("appointment") + "/api/appointments/";
    static final String SERVICE_DOWN = "This service is temporarily unavailable, please try again";

    private Appointments() {}

    static boolean validId(String id) {
        return id != null && id.matches("[1-9][0-9]*");
    }

    /**
     * Loads the appointment and checks that it belongs to the logged-in patient.
     * On any problem it shows the error page and returns null.
     */
    static JsonObject loadOwned(HttpServletRequest req, HttpServletResponse resp, String appointmentId)
            throws ServletException, IOException {
        try {
            ApiClient.ApiResponse found = ApiClient.get(URL + appointmentId);
            if (found.statusCode != 200) {
                fail(req, resp, found.statusCode, Json.errorMessage(found.body,
                        found.statusCode >= 500 ? SERVICE_DOWN : "Appointment not found."));
                return null;
            }
            JsonObject appointment = Json.object(found.body);
            String owner = Json.text(appointment, "patient_id");
            String me = String.valueOf(req.getSession(false).getAttribute("patientId"));
            if (!owner.equals(me)) {
                fail(req, resp, HttpServletResponse.SC_FORBIDDEN, "That appointment belongs to another patient.");
                return null;
            }
            return appointment;
        } catch (IOException ex) {
            fail(req, resp, HttpServletResponse.SC_SERVICE_UNAVAILABLE, SERVICE_DOWN);
            return null;
        }
    }

    static void fail(HttpServletRequest req, HttpServletResponse resp, int status, String message)
            throws ServletException, IOException {
        resp.setStatus(status);
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
