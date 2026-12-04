
<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, java.util.Map" %>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Doctors & Available Slots - MediBook-30</title>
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

        <%
            Object sessionPatientName = session.getAttribute("patientName");
            Object sessionPatientId = session.getAttribute("patientId");

            String specialty = (String) request.getAttribute("specialty");
            String selectedDoctorId = (String) request.getAttribute("selectedDoctorId");
            String slotDate = (String) request.getAttribute("slotDate");

            String error = (String) request.getAttribute("error");
            String slotError = (String) request.getAttribute("slotError");

            @SuppressWarnings("unchecked")
            List<Map<String, String>> doctors =
                (List<Map<String, String>>) request.getAttribute("doctors");

            @SuppressWarnings("unchecked")
            List<Map<String, String>> slots =
                (List<Map<String, String>>) request.getAttribute("slots");
        %>

        <!-- Doctors Directory -->
        <div class="card">

            <h2>Doctors Directory</h2>

            <% if (sessionPatientId != null) { %>

                <p class="muted">
                    Signed in as
                    <strong><%= sessionPatientName %></strong>
                    (Patient ID: <%= sessionPatientId %>)
                </p>

            <% } %>

            <!-- Search by Specialty -->
            <form action="doctors" method="get"
                  class="inline-actions"
                  style="margin-bottom: 16px;">

                <input
                    type="text"
                    name="specialty"
                    value="<%= specialty != null ? specialty : "" %>"
                    placeholder="Filter by specialty (e.g. Cardiology)"
                    style="max-width: 280px;"
                >

                <button type="submit" class="btn">
                    Search
                </button>

                <a class="btn btn-secondary" href="doctors">
                    Reset
                </a>

            </form>

            <!-- Error Message -->
            <% if (error != null && !error.isEmpty()) { %>

                <div class="alert alert-error">
                    <%= error %>
                </div>

            <% } %>

            <!-- Doctors Table -->
            <div class="table-wrap">

                <table>

                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Name</th>
                            <th>Specialty</th>
                            <th>Fee</th>
                            <th>Room</th>
                            <th>Slots</th>
                        </tr>
                    </thead>

                    <tbody>

                        <%
                            if (doctors != null && !doctors.isEmpty()) {

                                for (Map<String, String> doc : doctors) {

                                    String docId = doc.getOrDefault("doctor_id", "");
                        %>

                        <tr>

                            <td>#<%= docId %></td>

                            <td>
                                <strong>
                                    <%= doc.getOrDefault("name", "") %>
                                </strong>
                            </td>

                            <td>
                                <span class="badge">
                                    <%= doc.getOrDefault("specialty", "") %>
                                </span>
                            </td>

                            <td>
                                <%= doc.getOrDefault("consultation_fee", "") %>
                            </td>

                            <td>
                                <%= doc.getOrDefault("room", "") %>
                            </td>

                            <td>

                                <a class="btn btn-secondary"
                                   href="doctors?doctorId=<%= docId %><%= (specialty != null && !specialty.isEmpty()) ? "&specialty=" + java.net.URLEncoder.encode(specialty, "UTF-8") : "" %>">

                                    View Slots

                                </a>

                            </td>

                        </tr>

                        <%
                                }

                            } else {
                        %>

                        <tr>
                            <td colspan="6" class="muted">
                                No doctors found.
                            </td>
                        </tr>

                        <%
                            }
                        %>

                    </tbody>

                </table>

            </div>

        </div>


        <!-- Available Slots -->

        <% if (selectedDoctorId != null && !selectedDoctorId.isEmpty()) { %>

            <div class="card">

                <h3>
                    Available Slots — Doctor #<%= selectedDoctorId %>
                </h3>

                <!-- Filter Slots by Date -->

                <form action="doctors"
                      method="get"
                      class="inline-actions"
                      style="margin-bottom: 16px;">

                    <input
                        type="hidden"
                        name="doctorId"
                        value="<%= selectedDoctorId %>"
                    >

                    <% if (specialty != null && !specialty.isEmpty()) { %>

                        <input
                            type="hidden"
                            name="specialty"
                            value="<%= specialty %>"
                        >

                    <% } %>

                    <input
                        type="text"
                        name="date"
                        value="<%= slotDate != null ? slotDate : "" %>"
                        placeholder="Date (YYYY-MM-DD, optional)"
                        style="max-width: 230px;"
                    >

                    <button type="submit" class="btn">
                        Filter Slots
                    </button>

                </form>


                <!-- Slot Error -->

                <% if (slotError != null && !slotError.isEmpty()) { %>

                    <div class="alert alert-error">
                        <%= slotError %>
                    </div>

                <% } %>


                <!-- Slots Table -->

                <div class="table-wrap">

                    <table>

                        <thead>

                            <tr>
                                <th>Slot ID</th>
                                <th>Date</th>
                                <th>Start Time</th>
                                <th>Status</th>
                                <th>Action</th>
                            </tr>

                        </thead>

                        <tbody>

                            <%
                                if (slots != null && !slots.isEmpty()) {

                                    for (Map<String, String> slot : slots) {

                                        String slotId = slot.getOrDefault("slot_id", "");
                            %>

                            <tr>

                                <td>#<%= slotId %></td>

                                <td>
                                    <%= slot.getOrDefault("slot_date", "") %>
                                </td>

                                <td>
                                    <%= slot.getOrDefault("start_time", "") %>
                                </td>

                                <td>
                                    <span class="badge">
                                        <%= slot.getOrDefault("status", "") %>
                                    </span>
                                </td>

                                <td>

                                    <a class="btn"
                                       href="book.jsp?doctorId=<%= java.net.URLEncoder.encode(selectedDoctorId, "UTF-8") %>&slotId=<%= java.net.URLEncoder.encode(slotId, "UTF-8") %>">

                                        Book Slot

                                    </a>

                                </td>

                            </tr>

                            <%
                                    }

                                } else {
                            %>

                            <tr>

                                <td colspan="5" class="muted">
                                    No available slots found.
                                </td>

                            </tr>

                            <%
                                }
                            %>

                        </tbody>

                    </table>

                </div>

            </div>

        <% } %>

    </main>

</body>
</html>
