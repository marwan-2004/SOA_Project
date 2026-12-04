<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Register - MediBook-30</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <h2>Patient Registration</h2>
    <% String errorMsg = (String) request.getAttribute("error"); %>
    <% String successMsg = (String) request.getAttribute("success"); %>
    <% if (errorMsg != null) { %>
        <p style="color:red;"><%= errorMsg %></p>
    <% } %>
    <% if (successMsg != null) { %>
        <p style="color:green;"><%= successMsg %></p>
    <% } %>
    <form method="post" action="register">
        <label>Name:</label><br>
        <input type="text" name="name" required><br><br>

        <label>Email:</label><br>
        <input type="email" name="email" required><br><br>

        <label>Phone (01xxxxxxxxx):</label><br>
        <input type="text" name="phone" required><br><br>

        <label>Password:</label><br>
        <input type="password" name="password" required><br><br>

        <label>Insurance Plan (optional: BASIC or GOLD):</label><br>
        <input type="text" name="insurance_plan_code"><br><br>

        <button type="submit">Register</button>
    </form>
    <br>
    <a href="index.jsp">Back to Home</a>
</body>
</html>