<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title><%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <%@ include file="nav.jspf" %>
    <main class="container">
        <div class="card" style="max-width: 560px; margin: 0 auto;">
            <h2><%= com.medibook.AppConfig.clinicName() %> Clinic System</h2>
            <p>Book clinic appointments online.</p>
            <div class="inline-actions">
                <a class="btn" href="doctors">Doctors &amp; Slots</a>
                <a class="btn btn-secondary" href="register.jsp">Patient Registration</a>
                <a class="btn btn-secondary" href="login.jsp">Patient Login</a>
                <a class="btn btn-secondary" href="health">System Health (JSON)</a>
            </div>
            <p class="muted">Doctors &amp; Slots requires you to log in.</p>
        </div>
    </main>
</body>
</html>
