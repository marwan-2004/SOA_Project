<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, java.util.Map" %>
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
            String patientName = String.valueOf(session.getAttribute("patientName"))
                    .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
            String completedVisits = (String) request.getAttribute("completedVisits");
            String planCode = (String) request.getAttribute("insurancePlanCode");
            boolean cancelledNotice = "1".equals(request.getParameter("cancelled"));

            @SuppressWarnings("unchecked")
            List<Map<String, String>> appointments =
                    (List<Map<String, String>>) request.getAttribute("appointments");
        %>
        <div class="card">
            <h2>My Appointments</h2>
            <% if (patientIdObj != null) { %>
                <p class="muted">
                    Signed in as <strong><%= patientName %></strong> (ID: #<%= patientIdObj %>)
                    <% if (planCode != null && !planCode.isEmpty()) { %>
                        | Plan: <span class="badge"><%= planCode %></span>
                    <% } %>
                    <% if (completedVisits != null && !completedVisits.isEmpty()) { %>
                        | Completed Visits: <strong><%= completedVisits %></strong>
                    <% } %>
                </p>
            <% } %>

            <% if (cancelledNotice) { %>
                <p class="alert">Appointment cancelled successfully. The slot and invoice have been updated.</p>
            <% } %>

            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Doctor ID</th>
                            <th>Slot ID</th>
                            <th>Reason</th>
                            <th>Status</th>
                            <th>Date</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        <%
                            if (appointments != null && !appointments.isEmpty()) {
                                for (Map<String, String> appt : appointments) {
                                    String apptId = appt.getOrDefault("appointment_id", "");
                                    String status = appt.getOrDefault("status", "");
                        %>
                        <tr>
                            <td>#<%= apptId %></td>
                            <td>#<%= appt.getOrDefault("doctor_id", "") %></td>
                            <td>#<%= appt.getOrDefault("slot_id", "") %></td>
                            <td><%= appt.getOrDefault("reason", "") %></td>
                            <td><span class="badge"><%= status %></span></td>
                            <td><%= appt.getOrDefault("created_at", "") %></td>
                            <td>
                                <% if ("CONFIRMED".equals(status)) { %>
                                    <form action="cancel-appointment" method="post" style="display:inline;">
                                        <input type="hidden" name="appointmentId" value="<%= apptId %>">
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
