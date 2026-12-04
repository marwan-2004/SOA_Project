<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Patient Login - MediBook-30</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <header class="topbar">
        <a class="brand" href="index.jsp">MediBook-30</a>
        <nav class="nav-links">
            <a href="index.jsp">Home</a>
            <a href="doctors">Doctors</a>
            <a href="register.jsp">Register</a>
        </nav>
    </header>

    <main class="container">
        <div class="card" style="max-width: 460px; margin: 0 auto;">
            <h2>Patient Login</h2>

            <%
                Object sessionPatientId = session.getAttribute("patientId");
                Object sessionPatientName = session.getAttribute("patientName");
                if (sessionPatientId != null) {
            %>
                <div class="alert alert-success">
                    Logged in as <strong><%= sessionPatientName %></strong> (ID: <%= sessionPatientId %>).
                </div>
            <%
                }

                String error = (String) request.getAttribute("error");
                if (error != null && !error.isEmpty()) {
            %>
                <div class="alert alert-error"><%= error %></div>
            <%
                }
            %>

            <form action="login" method="post">
                <div class="form-group">
                    <label for="email">Email</label>
                    <input type="email" id="email" name="email" required>
                </div>

                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" required>
                </div>

                <div class="inline-actions">
                    <button type="submit" class="btn">Login</button>
                    <a class="btn btn-secondary" href="register.jsp">Create Account</a>
                </div>
            </form>
        </div>
    </main>
</body>
</html>