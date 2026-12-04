package com.medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.io.PrintWriter;

@WebServlet("/health")
public class HealthServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        resp.setContentType("application/json; charset=UTF-8");
        PrintWriter out = resp.getWriter();

        StringBuilder json = new StringBuilder();
        json.append("{\n");
        json.append("  \"webapp\": \"UP\",\n");
        json.append("  \"services\": {\n");
        json.append("    \"appointment\": ").append(checkService("http://localhost:5001/health")).append(",\n");
        json.append("    \"doctor\": ").append(checkService("http://localhost:5002/health")).append(",\n");
        json.append("    \"billing\": ").append(checkService("http://localhost:5003/health")).append(",\n");
        json.append("    \"patient\": ").append(checkService("http://localhost:5004/health")).append(",\n");
        json.append("    \"notification\": ").append(checkService("http://localhost:5005/health")).append("\n");
        json.append("  }\n");
        json.append("}");

        out.print(json.toString());
        out.flush();
    }

    private String checkService(String url) {
        try {
            ApiClient.ApiResponse res = ApiClient.sendRequest("GET", url, null);
            return res.statusCode == 200 ? "\"UP\"" : "\"DOWN (" + res.statusCode + ")\"";
        } catch (IOException e) {
            return "\"DOWN\"";
        }
    }
}