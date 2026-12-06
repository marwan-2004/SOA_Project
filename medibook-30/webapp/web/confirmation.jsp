<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%! private String esc(Object value) {
    if (value == null) return "";
    return value.toString().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&#39;");
} %>
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>Booking Confirmed - <%= com.medibook.AppConfig.clinicName() %></title><link rel="stylesheet" href="css/style.css"></head>
<body>
<%@ include file="nav.jspf" %>
<main class="container"><div class="card" style="max-width:620px;margin:auto">
    <h2>Appointment confirmed</h2>
    <p class="alert alert-success">Appointment #<strong><%= esc(request.getAttribute("appointmentId")) %></strong> is confirmed.</p>
    <table><tbody>
        <tr><th>Doctor</th><td><%= esc(request.getAttribute("doctorName")) %></td></tr>
        <tr><th>Room</th><td><%= esc(request.getAttribute("room")) %></td></tr>
        <tr><th>Date and time</th><td><%= esc(request.getAttribute("slotDate")) %> at <%= esc(request.getAttribute("startTime")) %></td></tr>
        <tr><th>Insurance covered</th><td><%= esc(request.getAttribute("insuranceCovered")) %> <%= com.medibook.AppConfig.currency() %></td></tr>
        <tr><th>Booking fee</th><td><%= esc(request.getAttribute("bookingFee")) %> <%= com.medibook.AppConfig.currency() %></td></tr>
        <tr><th>Total due</th><td><strong><%= esc(request.getAttribute("total")) %> <%= com.medibook.AppConfig.currency() %></strong></td></tr>
    </tbody></table>
    <% if ("SENT".equals(request.getAttribute("notification"))) { %>
        <p class="muted">Confirmation email and SMS were logged.</p>
    <% } else { %>
        <p class="alert alert-error">The booking succeeded, but the confirmation notification could not be sent.</p>
    <% } %>
    <a class="btn" href="doctors">Browse doctors</a>
</div></main>
</body>
</html>
