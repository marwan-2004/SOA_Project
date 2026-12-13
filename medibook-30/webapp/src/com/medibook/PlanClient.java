package com.medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

/** Loads the insurance plans from the Billing service so no plan is hard-coded in the pages. */
public final class PlanClient {
    private PlanClient() {}

    /** @return list of {code, name}; empty if Billing is unavailable */
    public static List<String[]> fetchPlans() {
        List<String[]> plans = new ArrayList<>();
        try {
            ApiClient.ApiResponse res = ApiClient.sendRequest("GET", AppConfig.url("billing") + "/api/billing/plans", null);
            if (res.statusCode != 200 || res.body == null) return plans;
            JsonElement root = Json.parse(res.body);
            if (!root.isJsonArray()) return plans;
            for (JsonElement item : root.getAsJsonArray()) {
                if (!item.isJsonObject()) continue;
                JsonObject plan = item.getAsJsonObject();
                String code = Json.text(plan, "plan_code"), name = Json.text(plan, "plan_name");
                if (!code.isEmpty()) plans.add(new String[] {code, name.isEmpty() ? code : name});
            }
        } catch (IOException ignored) {
            // Billing down: the form simply offers "None"
        }
        return plans;
    }
}
