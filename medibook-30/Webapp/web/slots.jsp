<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, java.util.Map" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Available Slots - MediBook-30</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <header class="topbar">
        <a class="brand" href="index.jsp">MediBook-30</a>
        <nav class="nav-links">
            <a href="index.jsp">Home</a>
            <a href="doctors">Doctors</a>
            <a href="login.jsp">Login</a>
        </nav>
    </header>
    <main class="container">
        <div class="card">
            <h2>Available Slots — Doctor #<%= request.getAttribute("doctorId") %></h2>
            <form action="slots" method="get" class="inline-actions">
                <input type="hidden" name="doctorId" value="<%= request.getAttribute("doctorId") %>">
                <label for="date">Filter by date</label>
                <input type="date" id="date" name="date" value="<%= request.getAttribute("date") %>">
                <button type="submit" class="btn">Filter</button>
                <a class="btn btn-secondary" href="slots?doctorId=<%= request.getAttribute("doctorId") %>">Clear</a>
            </form>

            <%
                @SuppressWarnings("unchecked")
                Map<String, List<Map<String, String>>> slotsByDate =
                    (Map<String, List<Map<String, String>>>) request.getAttribute("slotsByDate");
                if (slotsByDate == null || slotsByDate.isEmpty()) {
            %>
                <p class="muted">No available slots found for this date.</p>
            <%
                } else {
                    for (Map.Entry<String, List<Map<String, String>>> entry : slotsByDate.entrySet()) {
            %>
                <h3><%= entry.getKey() %></h3>
                <div class="table-wrap">
                    <table>
                        <thead><tr><th>Time</th><th>Action</th></tr></thead>
                        <tbody>
                        <% for (Map<String, String> slot : entry.getValue()) {
                               String slotId = slot.getOrDefault("slot_id", ""); %>
                            <tr>
                                <td><%= slot.getOrDefault("start_time", "") %></td>
                                <td><a class="btn" href="book.jsp?doctorId=<%= request.getAttribute("doctorId") %>&amp;slotId=<%= slotId %>">Book Slot</a></td>
                            </tr>
                        <% } %>
                        </tbody>
                    </table>
                </div>
            <%
                    }
                }
            %>
        </div>
    </main>
</body>
</html>
