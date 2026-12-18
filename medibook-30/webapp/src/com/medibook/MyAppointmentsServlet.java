package com.medibook;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {

    private static final String DOCTORS_URL = AppConfig.url("doctor") + "/api/doctors/";
    private static final String SLOTS_URL = AppConfig.url("doctor") + "/api/slots/";
    private static final String PATIENT_BASE_URL = AppConfig.url("patient") + "/api/patients/";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        long patientId = Long.parseLong(String.valueOf(session.getAttribute("patientId")));
        String url = PATIENT_BASE_URL + patientId + "/appointments";

        try {
            ApiClient.ApiResponse apiResp = ApiClient.get(url);
            if (apiResp.statusCode != 200) {
                resp.setStatus(apiResp.statusCode);
                String fallback = apiResp.statusCode >= 500
                        ? "This service is temporarily unavailable, please try again"
                        : "Could not load your appointments (HTTP " + apiResp.statusCode + ").";
                req.setAttribute("errorMessage", Json.errorMessage(apiResp.body, fallback));
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
                return;
            }

            JsonObject root = Json.object(apiResp.body);
            req.setAttribute("completedVisits", Json.text(root, "completed_visits"));
            req.setAttribute("insurancePlanCode", Json.text(root, "insurance_plan_code"));

            List<Map<String, String>> appointments = new ArrayList<>();
            Map<String, JsonObject> doctors = new HashMap<>();
            Map<String, JsonObject> slots = new HashMap<>();
            if (root != null && root.has("appointments") && root.get("appointments").isJsonArray()) {
                JsonArray arr = root.getAsJsonArray("appointments");
                for (JsonElement el : arr) {
                    if (!el.isJsonObject()) {
                        continue;
                    }
                    JsonObject obj = el.getAsJsonObject();
                    Map<String, String> item = new HashMap<>();
                    for (String key : obj.keySet()) {
                        item.put(key, Json.text(obj, key));
                    }
                    enrich(item, doctors, slots);
                    appointments.add(item);
                }
            }
            req.setAttribute("appointments", appointments);
            req.getRequestDispatcher("/my-appointments.jsp").forward(req, resp);
        } catch (IOException ex) {
            resp.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            req.setAttribute("errorMessage", "This service is temporarily unavailable, please try again");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
        }
    }

    /** Adds the doctor's name and room and the slot's date and time. Missing details just stay empty. */
    private void enrich(Map<String, String> item, Map<String, JsonObject> doctors, Map<String, JsonObject> slots) {
        JsonObject doctor = lookup(doctors, DOCTORS_URL, item.get("doctor_id"));
        JsonObject slot = lookup(slots, SLOTS_URL, item.get("slot_id"));
        item.put("doctor_name", Json.text(doctor, "name"));
        item.put("room", Json.text(doctor, "room"));
        item.put("slot_date", Json.text(slot, "slot_date"));
        item.put("start_time", Json.text(slot, "start_time"));
    }

    private JsonObject lookup(Map<String, JsonObject> cache, String baseUrl, String id) {
        if (id == null || id.isEmpty()) {
            return new JsonObject();
        }
        return cache.computeIfAbsent(id, key -> {
            try {
                ApiClient.ApiResponse res = ApiClient.get(baseUrl + key);
                return res.statusCode == 200 ? Json.object(res.body) : new JsonObject();
            } catch (IOException ex) {
                return new JsonObject();
            }
        });
    }
}
