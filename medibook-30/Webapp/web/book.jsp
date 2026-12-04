<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Book Appointment - MediBook-30</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <header class="topbar">
        <a class="brand" href="index.jsp">MediBook-30</a>
        <nav class="nav-links">
            <a href="index.jsp">Home</a>
            <a href="doctors">Doctors</a>
            <a href="login.jsp">Login</a>
            <a href="register.jsp">Register</a>
        </nav>
    </header>

    <main class="container">
        <div class="card" style="max-width: 540px; margin: 0 auto;">
            <h2>Book Appointment</h2>

            <%
                Object sessionPatientId = session.getAttribute("patientId");
                Object sessionPatientName = session.getAttribute("patientName");

                String attrPatientId = (String) request.getAttribute("patientId");
                String attrDoctorId = (String) request.getAttribute("doctorId");
                String attrSlotId = (String) request.getAttribute("slotId");

                String patientIdVal = (attrPatientId != null && !attrPatientId.isEmpty())
                        ? attrPatientId
                        : (sessionPatientId != null ? String.valueOf(sessionPatientId) : "");
                String doctorIdVal = (attrDoctorId != null && !attrDoctorId.isEmpty())
                        ? attrDoctorId
                        : (request.getParameter("doctorId") != null ? request.getParameter("doctorId") : "");
                String slotIdVal = (attrSlotId != null && !attrSlotId.isEmpty())
                        ? attrSlotId
                        : (request.getParameter("slotId") != null ? request.getParameter("slotId") : "");

                String success = (String) request.getAttribute("success");
                String error = (String) request.getAttribute("error");
            %>

            <% if (sessionPatientId != null) { %>
                <p class="muted">Logged in as <strong><%= sessionPatientName %></strong> (ID: <%= sessionPatientId %>)</p>
            <% } %>

            <% if (success != null && !success.isEmpty()) { %>
                <div class="alert alert-success"><%= success %></div>
            <% } %>

            <% if (error != null && !error.isEmpty()) { %>
                <div class="alert alert-error"><%= error %></div>
            <% } %>

            <form action="book" method="post">
                <div class="form-group">
                    <label for="patientId">Patient ID</label>
                    <input type="text" id="patientId" name="patientId" value="<%= patientIdVal %>" required>
                </div>

                <div class="form-group">
                    <label for="doctorId">Doctor ID</label>
                    <input type="text" id="doctorId" name="doctorId" value="<%= doctorIdVal %>" required>
                </div>

                <div class="form-group">
                    <label for="slotId">Slot ID</label>
                    <input type="text" id="slotId" name="slotId" value="<%= slotIdVal %>" required>
                </div>

                <div class="inline-actions">
                    <button type="submit" class="btn">Confirm Booking</button>
                    <a class="btn btn-secondary" href="doctors">Back to Doctors</a>
                </div>
            </form>
        </div>
    </main>
</body>
</html>