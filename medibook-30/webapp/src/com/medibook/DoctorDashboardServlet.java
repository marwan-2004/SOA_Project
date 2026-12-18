package com.medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@WebServlet(urlPatterns = {"/doctor", "/doctor/complete"})
public class DoctorDashboardServlet extends HttpServlet {

    private static final String DOCTORS_URL = AppConfig.url("doctor") + "/api/doctors";
    private static final String APPOINTMENTS_URL = AppConfig.url("appointment") + "/api/appointments";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        jakarta.servlet.http.HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        String doctorId = req.getParameter("doctorId");
        String date = req.getParameter("date");
        String cleanDoctorId = (doctorId != null) ? doctorId.trim() : "";
        String cleanDate = (date != null) ? date.trim() : "";

        try {
            ApiClient.ApiResponse doctorsResp = ApiClient.get(DOCTORS_URL);
            if (doctorsResp.statusCode != 200) {
                forwardError(req, resp, doctorsResp.statusCode,
                        Json.errorMessage(doctorsResp.body, "Could not load doctors."));
                return;
            }
            req.setAttribute("doctors", parseObjects(doctorsResp.body));

            List<Map<String, String>> appointments = new ArrayList<>();
            if (!cleanDoctorId.isEmpty()) {
                if (!cleanDoctorId.matches("[1-9][0-9]*")) {
                    forwardError(req, resp, HttpServletResponse.SC_BAD_REQUEST, "Invalid doctor ID.");
                    return;
                }

                StringBuilder query = new StringBuilder(APPOINTMENTS_URL)
                        .append("?doctor_id=")
                        .append(URLEncoder.encode(cleanDoctorId, StandardCharsets.UTF_8));
                if (!cleanDate.isEmpty()) {
                    query.append("&date=")
                            .append(URLEncoder.encode(cleanDate, StandardCharsets.UTF_8));
                }

                ApiClient.ApiResponse apptResp = ApiClient.get(query.toString());
                if (apptResp.statusCode != 200) {
                    forwardError(req, resp, apptResp.statusCode,
                            Json.errorMessage(apptResp.body, "Could not load doctor appointments."));
                    return;
                }
                appointments = parseAppointments(apptResp.body);
            }

            req.setAttribute("selectedDoctorId", cleanDoctorId);
            req.setAttribute("selectedDate", cleanDate);
            req.setAttribute("appointments", appointments);
            req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
        } catch (IOException ex) {
            forwardError(req, resp, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                    "This service is temporarily unavailable, please try again");
        }
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        jakarta.servlet.http.HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        String appointmentId = req.getParameter("appointmentId");
        String doctorId = req.getParameter("doctorId");
        String date = req.getParameter("date");

        if (appointmentId == null || !appointmentId.trim().matches("[1-9][0-9]*")) {
            forwardError(req, resp, HttpServletResponse.SC_BAD_REQUEST, "Invalid appointment ID.");
            return;
        }

        String completeUrl = APPOINTMENTS_URL + "/" + appointmentId.trim() + "/complete";
        try {
            ApiClient.ApiResponse completeResp = ApiClient.putJson(completeUrl, "{}");
            if (completeResp.statusCode != 200) {
                forwardError(req, resp, completeResp.statusCode,
                        Json.errorMessage(completeResp.body, "Could not mark appointment as completed."));
                return;
            }

            StringBuilder redirect = new StringBuilder(req.getContextPath()).append("/doctor?completed=1");
            if (doctorId != null && !doctorId.trim().isEmpty()) {
                redirect.append("&doctorId=")
                        .append(URLEncoder.encode(doctorId.trim(), StandardCharsets.UTF_8));
            }
            if (date != null && !date.trim().isEmpty()) {
                redirect.append("&date=")
                        .append(URLEncoder.encode(date.trim(), StandardCharsets.UTF_8));
            }
            resp.sendRedirect(redirect.toString());
        } catch (IOException ex) {
            forwardError(req, resp, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                    "This service is temporarily unavailable, please try again");
        }
    }

    private void forwardError(HttpServletRequest req, HttpServletResponse resp, int statusCode, String message)
            throws ServletException, IOException {
        resp.setStatus(statusCode > 0 ? statusCode : HttpServletResponse.SC_SERVICE_UNAVAILABLE);
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }

    private static List<Map<String, String>> parseObjects(String jsonArray) {
        List<Map<String, String>> list = new ArrayList<>();
        JsonElement root = Json.parse(jsonArray);
        if (!root.isJsonArray()) {
            return list;
        }
        for (JsonElement el : root.getAsJsonArray()) {
            if (!el.isJsonObject()) {
                continue;
            }
            JsonObject obj = el.getAsJsonObject();
            Map<String, String> map = new HashMap<>();
            for (String key : obj.keySet()) {
                map.put(key, Json.text(obj, key));
            }
            list.add(map);
        }
        return list;
    }

    private static List<Map<String, String>> parseAppointments(String jsonArray) {
        List<Map<String, String>> list = new ArrayList<>();
        JsonElement root = Json.parse(jsonArray);
        if (!root.isJsonArray()) {
            return list;
        }
        for (JsonElement el : root.getAsJsonArray()) {
            if (!el.isJsonObject()) {
                continue;
            }
            JsonObject obj = el.getAsJsonObject();
            Map<String, String> map = new HashMap<>();
            for (String key : obj.keySet()) {
                if (!"slot".equals(key)) {
                    map.put(key, Json.text(obj, key));
                }
            }
            JsonObject slotObj = Json.child(obj, "slot");
            map.put("slot_date", Json.text(slotObj, "slot_date"));
            map.put("start_time", Json.text(slotObj, "start_time"));
            list.add(map);
        }
        return list;
    }
}
