<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Request Error - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <%@ include file="nav.jspf" %>
    <%
        String message = (String) request.getAttribute("errorMessage");
        if (message == null) message = "Please try again later.";
        message = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                         .replace("\"", "&quot;").replace("'", "&#39;");
    %>
    <main class="container">
        <div class="card">
            <h2>We couldn’t complete that request</h2>
            <p class="alert alert-error"><%= message %></p>
            <a class="btn btn-secondary" href="index.jsp">Back to Home</a>
        </div>
    </main>
</body>
</html>
