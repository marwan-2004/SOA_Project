package com.medibook;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Loads the insurance plans from the Billing service so no plan is hard-coded in the pages. */
public final class PlanClient {
    private static final Pattern PLAN = Pattern.compile("\\{[^{}]*\\}");
    private static final Pattern CODE = Pattern.compile("\"plan_code\"\\s*:\\s*\"([^\"]+)\"");
    private static final Pattern NAME = Pattern.compile("\"plan_name\"\\s*:\\s*\"([^\"]*)\"");

    private PlanClient() {}

    /** @return list of {code, name}; empty if Billing is unavailable */
    public static List<String[]> fetchPlans() {
        List<String[]> plans = new ArrayList<>();
        try {
            ApiClient.ApiResponse res = ApiClient.sendRequest("GET", AppConfig.url("billing") + "/api/billing/plans", null);
            if (res.statusCode != 200 || res.body == null) return plans;
            Matcher obj = PLAN.matcher(res.body);
            while (obj.find()) {
                Matcher c = CODE.matcher(obj.group()), n = NAME.matcher(obj.group());
                if (c.find()) plans.add(new String[] {c.group(1), n.find() ? n.group(1) : c.group(1)});
            }
        } catch (IOException ignored) {
            // Billing down: the form simply offers "None"
        }
        return plans;
    }
}
