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
    <title>Reschedule - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <%@ include file="nav.jspf" %>
    <main class="container"><div class="card" style="max-width:620px;margin:auto">
        <%
            @SuppressWarnings("unchecked")
            List<Map<String, String>> freeSlots = (List<Map<String, String>>) request.getAttribute("freeSlots");
        %>
        <h2>Reschedule appointment #<%= esc(request.getAttribute("appointmentId")) %></h2>
        <p>With <strong><%= esc(request.getAttribute("doctorName")) %></strong>.
           Current time: <strong><%= esc(request.getAttribute("currentWhen")) %></strong>.
           The price does not change.</p>
        <% if (freeSlots == null || freeSlots.isEmpty()) { %>
            <p class="alert alert-error">This doctor has no other free slots right now.</p>
            <a class="btn btn-secondary" href="my-appointments">Back to my appointments</a>
        <% } else { %>
        <form action="reschedule" method="post">
            <input type="hidden" name="appointmentId" value="<%= esc(request.getAttribute("appointmentId")) %>">
            <div class="form-group"><label for="newSlotId">New date and time</label>
                <select id="newSlotId" name="newSlotId" required>
                    <% for (Map<String, String> slot : freeSlots) { %>
                    <option value="<%= esc(slot.get("slot_id")) %>"><%= esc(slot.get("slot_date")) %> at <%= esc(slot.get("start_time")) %></option>
                    <% } %>
                </select></div>
            <div class="inline-actions">
                <button class="btn" type="submit">Confirm new time</button>
                <a class="btn btn-secondary" href="my-appointments">Back</a>
            </div>
        </form>
        <% } %>
    </div></main>
</body>
</html>
