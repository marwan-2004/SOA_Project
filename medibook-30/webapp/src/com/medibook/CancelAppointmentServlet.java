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

    private static final String APPOINTMENTS_BASE_URL = AppConfig.url("appointment") + "/api/appointments/";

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
        if (appointmentId == null || !appointmentId.matches("[1-9][0-9]*")) {
            resp.setStatus(HttpServletResponse.SC_BAD_REQUEST);
            req.setAttribute("errorMessage", "Invalid appointment ID.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
            return;
        }

        String url = APPOINTMENTS_BASE_URL + appointmentId + "/cancel";
        try {
            ApiClient.ApiResponse apiResp = ApiClient.putJson(url, "{}");
            if (apiResp.statusCode != 200) {
                resp.setStatus(apiResp.statusCode);
                String fallback = apiResp.statusCode >= 500
                        ? "This service is temporarily unavailable, please try again"
                        : "Could not cancel appointment (HTTP " + apiResp.statusCode + ").";
                req.setAttribute("errorMessage", Json.errorMessage(apiResp.body, fallback));
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
                return;
            }

            resp.sendRedirect(req.getContextPath() + "/my-appointments?cancelled=1");
        } catch (IOException ex) {
            resp.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            req.setAttribute("errorMessage", "This service is temporarily unavailable, please try again");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
        }
    }
}
