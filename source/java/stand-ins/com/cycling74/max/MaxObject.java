package com.cycling74.max;

import java.util.ArrayList;
import java.util.List;

/** Stand-in for Max's max.jar, only for compiling and testing without Max (not shipped): keeps what goes out. */
public class MaxObject {
    public static final List<String> sent = new ArrayList<String>();

    protected void declareInlets(int[] types) {}
    protected void declareOutlets(int[] types) {}
    protected void createInfoOutlet(boolean on) {}
    protected void declareAttribute(String name) {}

    public static void post(String text) {
        sent.add("post " + text);
    }

    public static void error(String text) {
        sent.add("error " + text);
    }

    public final boolean outlet(int index, String text) {
        return sent.add(index + " " + text);
    }

    public final boolean outlet(int index, Atom[] atoms) {
        StringBuilder text = new StringBuilder().append(index);
        for (Atom each : atoms) {
            text.append(' ').append(each.value);
        }
        return sent.add(text.toString());
    }
}
