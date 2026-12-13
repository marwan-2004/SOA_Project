
<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="java.util.List, java.util.Map" %>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Doctors - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>

<body>

    <%@ include file="nav.jspf" %>

    <main class="container">

        <%
            Object sessionPatientName = session.getAttribute("patientName");
            Object sessionPatientId = session.getAttribute("patientId");

            String specialty = (String) request.getAttribute("specialty");

            @SuppressWarnings("unchecked")
            List<Map<String, String>> doctors =
                (List<Map<String, String>>) request.getAttribute("doctors");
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
                    placeholder="Filter by specialty"
                    style="max-width: 280px;"
                >

                <button type="submit" class="btn">
                    Search
                </button>

                <a class="btn btn-secondary" href="doctors">
                    Reset
                </a>

            </form>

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
                                <% String fee = doc.getOrDefault("consultation_fee", ""); %>
                                <%= fee.isEmpty() ? "" : String.format(java.util.Locale.US, "%.2f", Double.parseDouble(fee)) + " " + com.medibook.AppConfig.currency() %>
                            </td>

                            <td>
                                <%= doc.getOrDefault("room", "") %>
                            </td>

                            <td>

                                <a class="btn btn-secondary"
                                   href="slots?doctorId=<%= docId %>">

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


    </main>

</body>
</html>
