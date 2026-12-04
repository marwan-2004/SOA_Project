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
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@WebServlet("/doctors")
public class DoctorsServlet extends HttpServlet {

    private static final String DOCTORS_BASE_URL = "http://localhost:5002/api/doctors";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        resp.setCharacterEncoding("UTF-8");

        String specialty = req.getParameter("specialty");
        String selectedDoctorId = req.getParameter("doctorId");
        String slotDate = req.getParameter("date");

        String doctorsUrl = DOCTORS_BASE_URL;
        if (specialty != null && !specialty.trim().isEmpty()) {
            doctorsUrl += "?specialty=" + URLEncoder.encode(specialty.trim(), StandardCharsets.UTF_8);
        }

        List<Map<String, String>> doctors = new ArrayList<>();
        List<Map<String, String>> slots = new ArrayList<>();

        try {
            ApiClient.ApiResponse docResp = ApiClient.get(doctorsUrl);
            if (docResp.statusCode == 200) {
                doctors = parseJsonObjects(docResp.body);
            } else {
                String msg = extractJsonValue(docResp.body, "message");
                req.setAttribute("error", msg != null ? msg : "Failed to load doctors (HTTP " + docResp.statusCode + ")");
            }

            if (selectedDoctorId != null && !selectedDoctorId.trim().isEmpty()) {
                String slotsUrl = DOCTORS_BASE_URL + "/" + selectedDoctorId.trim() + "/slots";
                if (slotDate != null && !slotDate.trim().isEmpty()) {
                    slotsUrl += "?date=" + URLEncoder.encode(slotDate.trim(), StandardCharsets.UTF_8);
                }

                ApiClient.ApiResponse slotResp = ApiClient.get(slotsUrl);
                if (slotResp.statusCode == 200) {
                    slots = parseJsonObjects(slotResp.body);
                } else {
                    String msg = extractJsonValue(slotResp.body, "message");
                    req.setAttribute("slotError", msg != null ? msg : "Failed to load slots (HTTP " + slotResp.statusCode + ")");
                }
            }
        } catch (IOException ex) {
            req.setAttribute("error", "Doctor service is unreachable: " + ex.getMessage());
        }

        req.setAttribute("doctors", doctors);
        req.setAttribute("slots", slots);
        req.setAttribute("specialty", specialty != null ? specialty.trim() : "");
        req.setAttribute("selectedDoctorId", selectedDoctorId != null ? selectedDoctorId.trim() : "");
        req.setAttribute("slotDate", slotDate != null ? slotDate.trim() : "");

        req.getRequestDispatcher("/doctors.jsp").forward(req, resp);
    }

    private List<Map<String, String>> parseJsonObjects(String jsonArray) {
        List<Map<String, String>> result = new ArrayList<>();
        if (jsonArray == null) {
            return result;
        }
        Matcher objMatcher = Pattern.compile("\\{[^{}]*\\}").matcher(jsonArray);
        while (objMatcher.find()) {
            String objText = objMatcher.group();
            Map<String, String> map = new HashMap<>();
            Matcher fieldMatcher = Pattern.compile("\"([^\"]+)\"\\s*:\\s*(\"([^\"]*)\"|(-?\\d+(?:\\.\\d+)?)|true|false|null)")
                    .matcher(objText);
            while (fieldMatcher.find()) {
                String key = fieldMatcher.group(1);
                String val;
                if (fieldMatcher.group(3) != null) {
                    val = fieldMatcher.group(3);
                } else if (fieldMatcher.group(4) != null) {
                    val = fieldMatcher.group(4);
                } else {
                    String raw = fieldMatcher.group(2);
                    val = "null".equals(raw) ? "" : raw;
                }
                map.put(key, val);
            }
            if (!map.isEmpty()) {
                result.add(map);
            }
        }
        return result;
    }

    private String extractJsonValue(String json, String key) {
        if (json == null || key == null) {
            return null;
        }
        Matcher m = Pattern.compile("\"" + Pattern.quote(key) + "\"\\s*:\\s*\"([^\"]*)\"").matcher(json);
        return m.find() ? m.group(1) : null;
    }
}