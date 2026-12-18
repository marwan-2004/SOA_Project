package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;

@WebServlet("/cancel-appointment")
public class CancelAppointmentServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        String appointmentId = req.getParameter("appointmentId");
        if (!Appointments.validId(appointmentId)) {
            Appointments.fail(req, resp, HttpServletResponse.SC_BAD_REQUEST, "Invalid appointment ID.");
            return;
        }
        // a patient may only cancel their own appointments
        if (Appointments.loadOwned(req, resp, appointmentId) == null) {
            return;
        }

        try {
            ApiClient.ApiResponse apiResp = ApiClient.putJson(Appointments.URL + appointmentId + "/cancel", "{}");
            if (apiResp.statusCode != 200) {
                String fallback = apiResp.statusCode >= 500
                        ? Appointments.SERVICE_DOWN
                        : "Could not cancel appointment (HTTP " + apiResp.statusCode + ").";
                Appointments.fail(req, resp, apiResp.statusCode, Json.errorMessage(apiResp.body, fallback));
                return;
            }
            resp.sendRedirect(req.getContextPath() + "/my-appointments?cancelled=1");
        } catch (IOException ex) {
            Appointments.fail(req, resp, HttpServletResponse.SC_SERVICE_UNAVAILABLE, Appointments.SERVICE_DOWN);
        }
    }
}
