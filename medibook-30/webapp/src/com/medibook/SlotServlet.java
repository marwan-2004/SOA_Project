package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {
    private static final String DOCTORS_BASE_URL = AppConfig.url("doctor") + "/api/doctors";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        if (req.getSession(false) == null || req.getSession(false).getAttribute("patientId") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        String doctorId = req.getParameter("doctorId");
        if (doctorId == null || !doctorId.matches("\\d+")) {
            resp.setStatus(HttpServletResponse.SC_BAD_REQUEST);
            req.setAttribute("errorMessage", "Choose a valid doctor to view available slots.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
            return;
        }

        String date = req.getParameter("date");
        if (date != null && !date.trim().isEmpty() && !date.trim().matches("\\d{4}-\\d{2}-\\d{2}")) {
            resp.setStatus(HttpServletResponse.SC_BAD_REQUEST);
            req.setAttribute("errorMessage", "Enter the date in YYYY-MM-DD format.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
            return;
        }

        String url = DOCTORS_BASE_URL + "/" + doctorId + "/slots";
        if (date != null && !date.trim().isEmpty()) {
            url += "?date=" + URLEncoder.encode(date.trim(), StandardCharsets.UTF_8);
        }

        try {
            ApiClient.ApiResponse apiResp = ApiClient.get(url);
            if (apiResp.statusCode != 200) {
                resp.setStatus(apiResp.statusCode);
                String message = apiResp.statusCode >= 500 ? null
                        : DoctorsServlet.extractJsonValue(apiResp.body, "message");
                req.setAttribute("errorMessage", message != null ? message
                        : "The doctor service could not load available slots. Please try again later.");
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
                return;
            }

            Map<String, List<Map<String, String>>> slotsByDate = new LinkedHashMap<>();
            for (Map<String, String> slot : DoctorsServlet.parseJsonObjects(apiResp.body)) {
                String slotDate = slot.getOrDefault("slot_date", "Other");
                slotsByDate.computeIfAbsent(slotDate, key -> new ArrayList<>()).add(slot);
            }
            req.setAttribute("doctorId", doctorId);
            req.setAttribute("date", date != null ? date.trim() : "");
            req.setAttribute("slotsByDate", slotsByDate);
            req.getRequestDispatcher("/slots.jsp").forward(req, resp);
        } catch (IOException ex) {
            resp.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            req.setAttribute("errorMessage", "The doctor service is unavailable. Please try again later.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
        }
    }
}
