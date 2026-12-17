package com.cycling74.max;

/** Stand-in for Max's max.jar, only for compiling and testing without Max (not shipped). */
public class Atom {
    public final String value;

    private Atom(String value) {
        this.value = value;
    }

    public static Atom[] parse(String text, boolean skipFirst) {
        String[] words = text.split(" ");
        Atom[] atoms = new Atom[words.length];
        for (int i = 0; i < words.length; ++i) {
            atoms[i] = new Atom(words[i]);
        }
        return atoms;
    }
}
