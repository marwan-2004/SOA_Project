<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, java.util.Map" %>
<%! private String esc(Object value) {
    if (value == null) return "";
    return value.toString().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&#39;");
} %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>My Appointments - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <%@ include file="nav.jspf" %>
    <main class="container">
        <%
            Object patientIdObj = session.getAttribute("patientId");
            String completedVisits = (String) request.getAttribute("completedVisits");
            String planCode = (String) request.getAttribute("insurancePlanCode");
            boolean cancelledNotice = "1".equals(request.getParameter("cancelled"));
            boolean rescheduledNotice = "1".equals(request.getParameter("rescheduled"));

            @SuppressWarnings("unchecked")
            List<Map<String, String>> appointments =
                    (List<Map<String, String>>) request.getAttribute("appointments");
        %>
        <div class="card">
            <h2>My Appointments</h2>
            <% if (patientIdObj != null) { %>
                <p class="muted">
                    Signed in as <strong><%= esc(session.getAttribute("patientName")) %></strong> (ID: #<%= esc(patientIdObj) %>)
                    <% if (planCode != null && !planCode.isEmpty()) { %>
                        | Plan: <span class="badge"><%= esc(planCode) %></span>
                    <% } %>
                    <% if (completedVisits != null && !completedVisits.isEmpty()) { %>
                        | Completed Visits: <strong><%= esc(completedVisits) %></strong>
                    <% } %>
                </p>
            <% } %>

            <% if (cancelledNotice) { %>
                <p class="alert alert-success">Appointment cancelled successfully. The slot and invoice have been updated.</p>
            <% } %>
            <% if (rescheduledNotice) { %>
                <p class="alert alert-success">Appointment rescheduled successfully. A confirmation message was logged.</p>
            <% } %>

            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>No.</th>
                            <th>Doctor</th>
                            <th>Room</th>
                            <th>Date and time</th>
                            <th>Reason</th>
                            <th>Status</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        <%
                            if (appointments != null && !appointments.isEmpty()) {
                                for (Map<String, String> appt : appointments) {
                                    String apptId = appt.getOrDefault("appointment_id", "");
                                    String status = appt.getOrDefault("status", "");
                                    String doctorName = appt.getOrDefault("doctor_name", "");
                                    String when = appt.getOrDefault("slot_date", "").isEmpty() ? ""
                                            : appt.get("slot_date") + " at " + appt.getOrDefault("start_time", "");
                        %>
                        <tr>
                            <td>#<%= esc(apptId) %></td>
                            <td><%= doctorName.isEmpty() ? "Doctor #" + esc(appt.getOrDefault("doctor_id", "")) : esc(doctorName) %></td>
                            <td><%= esc(appt.getOrDefault("room", "")) %></td>
                            <td><%= when.isEmpty() ? "—" : esc(when) %></td>
                            <td><%= esc(appt.getOrDefault("reason", "")) %></td>
                            <td><span class="badge"><%= esc(status) %></span></td>
                            <td>
                                <% if ("CONFIRMED".equals(status)) { %>
                                    <a class="btn btn-secondary" href="reschedule?appointmentId=<%= esc(apptId) %>">Reschedule</a>
                                    <form action="cancel-appointment" method="post" style="display:inline;">
                                        <input type="hidden" name="appointmentId" value="<%= esc(apptId) %>">
                                        <button type="submit" class="btn btn-secondary">Cancel</button>
                                    </form>
                                <% } else { %>
                                    <span class="muted">—</span>
                                <% } %>
                            </td>
                        </tr>
                        <%
                                }
                            } else {
                        %>
                        <tr>
                            <td colspan="7" class="muted">No appointments found.</td>
                        </tr>
                        <%
                            }
                        %>
                    </tbody>
                </table>
            </div>
        </div>
    </main>
</body>
</html>
