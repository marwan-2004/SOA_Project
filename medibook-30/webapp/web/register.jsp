<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Register - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <%@ include file="nav.jspf" %>
    <%
        String errorMsg = (String) request.getAttribute("error");
        String successMsg = (String) request.getAttribute("success");
        if (errorMsg != null) errorMsg = errorMsg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
        if (successMsg != null) successMsg = successMsg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
    %>
    <main class="container">
        <div class="card" style="max-width: 460px; margin: 0 auto;">
            <h2>Patient Registration</h2>
            <% if (errorMsg != null) { %><div class="alert alert-error"><%= errorMsg %></div><% } %>
            <% if (successMsg != null) { %><div class="alert alert-success"><%= successMsg %> <a href="login.jsp">Log in now</a></div><% } %>
            <form method="post" action="register">
                <div class="form-group"><label for="name">Name</label>
                    <input type="text" id="name" name="name" required></div>
                <div class="form-group"><label for="email">Email</label>
                    <input type="email" id="email" name="email" required></div>
                <div class="form-group"><label for="phone">Phone (01xxxxxxxxx)</label>
                    <input type="text" id="phone" name="phone" required></div>
                <div class="form-group"><label for="password">Password</label>
                    <input type="password" id="password" name="password" required></div>
                <div class="form-group"><label for="insurance_plan_code">Insurance Plan (optional)</label>
                    <select id="insurance_plan_code" name="insurance_plan_code">
                        <option value="">None</option>
                        <% for (String[] plan : com.medibook.PlanClient.fetchPlans()) {
                               String code = plan[0].replace("&", "&amp;").replace("<", "&lt;").replace("\"", "&quot;");
                               String label = plan[1].replace("&", "&amp;").replace("<", "&lt;"); %>
                        <option value="<%= code %>"><%= code %> — <%= label %></option>
                        <% } %>
                    </select></div>
                <div class="inline-actions">
                    <button type="submit" class="btn">Register</button>
                    <a class="btn btn-secondary" href="login.jsp">I have an account</a>
                </div>
            </form>
        </div>
    </main>
</body>
</html>
