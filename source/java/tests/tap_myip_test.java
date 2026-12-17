import com.cycling74.max.MaxObject;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Runs the shipped tap_myip class with stand-ins for Max (scripts/check_java.py). */
public class tap_myip_test {
    private static int failed;

    private static void expect(String what, Object expected, Object got) {
        if (expected == null ? got != null : !expected.equals(got)) {
            System.out.println("FAILED " + what + ": expected " + expected + ", got " + got);
            ++failed;
        }
    }

    private static List<String[]> cards(String... rows) {
        List<String[]> list = new ArrayList<String[]>();
        for (String each : rows) {
            list.add(each.split(" "));
        }
        return list;
    }

    public static void main(String[] args) {
        List<String[]> mac = cards("lo0 127.0.0.1", "en0 fe80:0:0:0:1:2:3:4%en0 192.168.2.2", "en1 10.0.0.5");
        List<String[]> windows = cards("lo 127.0.0.1 0:0:0:0:0:0:0:1", "eth0", "eth1 169.254.7.7", "eth2 192.168.56.1", "wlan0 192.168.2.3");
        expect("Mac: en0, IPv4 first", "192.168.2.2", tap_myip.choose("en0", mac, "10.0.0.5"));
        expect("Mac: named interface", "10.0.0.5", tap_myip.choose("en1", mac, "192.168.2.2"));
        expect("Windows: the routed address", "192.168.2.3", tap_myip.choose("en0", windows, "192.168.2.3"));
        expect("Windows: no route", "192.168.56.1", tap_myip.choose("en0", windows, null));
        expect("Windows: useless route", "192.168.56.1", tap_myip.choose("en0", windows, "0.0.0.0"));
        expect("a named interface is not replaced", null, tap_myip.choose("eth0", windows, "192.168.2.3"));
        expect("an unknown name is not replaced", null, tap_myip.choose("eth9", windows, "192.168.2.3"));
        expect("loopback when named", "127.0.0.1", tap_myip.choose("lo", windows, "192.168.2.3"));
        expect("IPv6 only", "fe80:0:0:0:1:2:3:4%5", tap_myip.choose("eth3", cards("eth3 fe80:0:0:0:1:2:3:4%5"), null));
        expect("en0 without address", "10.1.1.1", tap_myip.choose("en0", cards("en0", "en1 10.1.1.1"), null));
        expect("no network", null, tap_myip.choose("en0", cards("lo 127.0.0.1"), null));

        tap_myip object = new tap_myip();
        expect("silent when created", 0, MaxObject.sent.size());
        object.get_interfaces();
        expect("end of the list", "1 get_interfaces complete", MaxObject.sent.get(MaxObject.sent.size() - 1));
        for (String each : MaxObject.sent) {
            expect("names come out of the right outlet", true, each.startsWith("1 "));
        }
        MaxObject.sent.clear();
        object.bang();
        expect("one answer to a bang", 1, MaxObject.sent.size());
        String answer = MaxObject.sent.get(0);
        expect("address left or a message: " + answer, true, answer.matches("0 [0-9.]+") || answer.startsWith("post tap.myip: no address"));
        System.out.println(failed == 0 ? "tap_myip: all tests passed" : failed + " failed");
        System.exit(failed == 0 ? 0 : 1);
    }
}
