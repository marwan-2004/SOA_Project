package com.medibook;

import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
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

        JsonObject services = new JsonObject();
        for (String name : new String[] {"appointment", "doctor", "billing", "patient", "notification"}) {
            services.addProperty(name, checkService(AppConfig.url(name) + "/health"));
        }
        JsonObject json = new JsonObject();
        json.addProperty("webapp", "UP");
        json.add("services", services);

        out.print(new GsonBuilder().setPrettyPrinting().create().toJson(json));
        out.flush();
    }

    private String checkService(String url) {
        try {
            ApiClient.ApiResponse res = ApiClient.sendRequest("GET", url, null);
            return res.statusCode == 200 ? "UP" : "DOWN (" + res.statusCode + ")";
        } catch (IOException e) {
            return "DOWN";
        }
    }
}