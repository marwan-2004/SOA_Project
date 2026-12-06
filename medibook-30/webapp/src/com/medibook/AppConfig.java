package com.medibook;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Properties;

/** Reads WEB-INF/classes/medibook.properties. Nothing environment-specific is hard-coded in servlets or JSPs. */
public final class AppConfig {
    private static final Properties PROPS = new Properties();

    static {
        try (InputStream in = AppConfig.class.getResourceAsStream("/medibook.properties")) {
            if (in != null) PROPS.load(new InputStreamReader(in, StandardCharsets.UTF_8));
        } catch (IOException ignored) {
            // fall back to the defaults below
        }
    }

    private AppConfig() {}

    public static String clinicName() { return PROPS.getProperty("clinic.name", "MediBook"); }

    public static String currency() { return PROPS.getProperty("currency", ""); }

    /** Base URL of a service, e.g. url("billing") -> http://localhost:5003 */
    public static String url(String service) {
        return PROPS.getProperty("service." + service + ".url", "http://localhost");
    }
}
