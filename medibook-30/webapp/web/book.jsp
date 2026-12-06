<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Review Booking - <%= com.medibook.AppConfig.clinicName() %></title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
<%@ include file="nav.jspf" %>
<main class="container"><div class="card" style="max-width:600px;margin:auto">
    <h2>Review appointment</h2>
    <p>Doctor #<%= request.getAttribute("doctorId") %> · Slot #<%= request.getAttribute("slotId") %></p>
    <table><tbody>
        <tr><th>Consultation fee</th><td><%= request.getAttribute("consultationFee") %> <%= com.medibook.AppConfig.currency() %></td></tr>
        <tr><th>Loyalty discount</th><td>−<%= request.getAttribute("loyaltyDiscount") %> <%= com.medibook.AppConfig.currency() %></td></tr>
        <tr><th>Insurance coverage</th><td>−<%= request.getAttribute("insuranceCovered") %> <%= com.medibook.AppConfig.currency() %></td></tr>
        <tr><th>Booking fee</th><td><%= request.getAttribute("bookingFee") %> <%= com.medibook.AppConfig.currency() %></td></tr>
        <tr><th>Total due</th><td><strong><%= request.getAttribute("total") %> <%= com.medibook.AppConfig.currency() %></strong></td></tr>
    </tbody></table>
    <form action="book" method="post">
        <input type="hidden" name="doctorId" value="<%= request.getAttribute("doctorId") %>">
        <input type="hidden" name="slotId" value="<%= request.getAttribute("slotId") %>">
        <div class="form-group"><label for="reason">Reason for visit</label><input type="text" id="reason" name="reason" maxlength="255" required></div>
        <div class="inline-actions"><button class="btn" type="submit">Confirm booking</button><a class="btn btn-secondary" href="slots?doctorId=<%= request.getAttribute("doctorId") %>">Back to slots</a></div>
    </form>
</div></main>
</body>
</html>
