<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, java.util.Map" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Doctor Dashboard - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css">
</head>
<body>
    <%@ include file="nav.jspf" %>
    <main class="container">
        <%
            String selectedDoctorId = (String) request.getAttribute("selectedDoctorId");
            String selectedDate = (String) request.getAttribute("selectedDate");
            boolean completedNotice = "1".equals(request.getParameter("completed"));

            @SuppressWarnings("unchecked")
            List<Map<String, String>> doctors =
                    (List<Map<String, String>>) request.getAttribute("doctors");
            @SuppressWarnings("unchecked")
            List<Map<String, String>> appointments =
                    (List<Map<String, String>>) request.getAttribute("appointments");
        %>
        <div class="card">
            <h2>Doctor Dashboard</h2>

            <% if (completedNotice) { %>
                <p class="alert">Appointment marked as completed and patient visit count updated.</p>
            <% } %>

            <form action="<%= request.getContextPath() %>/doctor" method="get" class="inline-actions" style="margin-bottom: 16px;">
                <select name="doctorId" required style="max-width: 280px;">
                    <option value="">-- Select Doctor --</option>
                    <%
                        if (doctors != null) {
                            for (Map<String, String> doc : doctors) {
                                String docId = doc.getOrDefault("doctor_id", "");
                                String docName = doc.getOrDefault("name", "");
                                String spec = doc.getOrDefault("specialty", "");
                                boolean isSelected = docId.equals(selectedDoctorId);
                    %>
                    <option value="<%= docId %>" <%= isSelected ? "selected" : "" %>>
                        #<%= docId %> - <%= docName %> (<%= spec %>)
                    </option>
                    <%
                            }
                        }
                    %>
                </select>

                <input type="date"
                       name="date"
                       value="<%= selectedDate != null ? selectedDate : "" %>"
                       style="max-width: 200px;">

                <button type="submit" class="btn">Load Appointments</button>
                <a class="btn btn-secondary" href="<%= request.getContextPath() %>/doctor">Reset</a>
            </form>

            <% if (selectedDoctorId != null && !selectedDoctorId.isEmpty()) { %>
                <div class="table-wrap">
                    <table>
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Date</th>
                                <th>Time</th>
                                <th>Patient</th>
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
                                        String patientLabel = appt.getOrDefault("patient_name", "");
                                        String pid = appt.getOrDefault("patient_id", "");
                                        if (patientLabel.isEmpty()) {
                                            patientLabel = "Patient #" + pid;
                                        } else {
                                            patientLabel = patientLabel + " (#" + pid + ")";
                                        }
                            %>
                            <tr>
                                <td>#<%= apptId %></td>
                                <td><%= appt.getOrDefault("slot_date", "") %></td>
                                <td><%= appt.getOrDefault("start_time", "") %></td>
                                <td><%= patientLabel %></td>
                                <td><%= appt.getOrDefault("reason", "") %></td>
                                <td><span class="badge"><%= status %></span></td>
                                <td>
                                    <% if ("CONFIRMED".equals(status)) { %>
                                        <form action="<%= request.getContextPath() %>/doctor/complete" method="post" style="display:inline;">
                                            <input type="hidden" name="appointmentId" value="<%= apptId %>">
                                            <input type="hidden" name="doctorId" value="<%= selectedDoctorId %>">
                                            <input type="hidden" name="date" value="<%= selectedDate != null ? selectedDate : "" %>">
                                            <button type="submit" class="btn">Mark completed</button>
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
                                <td colspan="7" class="muted">No appointments found for the selected filter.</td>
                            </tr>
                            <%
                                }
                            %>
                        </tbody>
                    </table>
                </div>
            <% } else { %>
                <p class="muted">Select a doctor (and optionally a date) to view appointments.</p>
            <% } %>
        </div>
    </main>
</body>
</html>
