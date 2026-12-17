import com.cycling74.max.Atom;
import com.cycling74.max.DataTypes;
import com.cycling74.max.MaxObject;

import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * The computer's IP address, for the abstraction patchers/tap.myip.maxpat (mxj tap_myip).
 *
 * Rewritten 2026 from the compiled class of TapTools 2.x/3.x (its source was never in the repository; the class is in
 * the history, parent of 2955894). Same inlet, outlets, messages and attribute. What differs:
 * - The original only answered for the interface "en0", the first network card of a Mac, so on Windows a bang gave
 *   nothing. The start value is still "en0"; where it does not exist or has no address, the address this computer
 *   uses for its connections is taken. An interface the user names is never replaced by another one.
 * - IPv4 is preferred: the original took the first address, which today often is a link-local IPv6 one.
 * - The interfaces are read again at every bang, so a connection made later is found.
 *
 * Compile for Java 8 (the oldest one Max 9 users have): see scripts/check_java.py.
 */
public class tap_myip extends MaxObject {
    private static final int IP_OUTLET = 0;
    private static final int NAME_OUTLET = 1;
    private static final String DEFAULT_INTERFACE = "en0";

    private String network_interface = DEFAULT_INTERFACE;

    public tap_myip() {
        declareInlets(new int[] {DataTypes.ALL});
        declareOutlets(new int[] {DataTypes.ALL, DataTypes.ALL});
        createInfoOutlet(false);
        declareAttribute("network_interface");
    }

    /** The names of all interfaces, one after the other, then "get_interfaces complete". */
    public void get_interfaces() {
        for (String[] each : interfaces()) {
            outlet(NAME_OUTLET, Atom.parse(each[0], false));
        }
        outlet(NAME_OUTLET, "get_interfaces complete");
    }

    public void bang() {
        String address = choose(network_interface, interfaces(), routed());
        if (address != null) {
            outlet(IP_OUTLET, Atom.parse(address, false));
        }
        else {
            post("tap.myip: no address for " + network_interface + " (get_interfaces lists the interfaces)");
        }
    }

    /**
     * Which address to report. Each interface is {name, address, address, ...}; routed is the address the computer
     * uses for its connections, or null. Returns null if there is none.
     */
    static String choose(String wanted, List<String[]> interfaces, String routed) {
        for (String[] each : interfaces) {
            if (each[0].equals(wanted) && each.length > 1) {
                for (int i = 1; i < each.length; ++i) {
                    if (isIPv4(each[i])) {
                        return each[i];
                    }
                }
                return each[1];
            }
        }
        if (!DEFAULT_INTERFACE.equals(wanted)) {
            return null;
        }
        if (routed != null && isUsable(routed)) {
            return routed;
        }
        for (String[] each : interfaces) {
            for (int i = 1; i < each.length; ++i) {
                if (isUsable(each[i])) {
                    return each[i];
                }
            }
        }
        return null;
    }

    private static boolean isIPv4(String address) {
        return address.indexOf(':') < 0;
    }

    /** An IPv4 address other computers can reach: not this computer itself, not a self-assigned one, not "any". */
    private static boolean isUsable(String address) {
        return isIPv4(address) && !address.startsWith("127.") && !address.startsWith("169.254.") && !address.startsWith("0.");
    }

    private static List<String[]> interfaces() {
        List<String[]> found = new ArrayList<String[]>();
        try {
            for (NetworkInterface each : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                List<String> row = new ArrayList<String>();
                row.add(each.getName());
                for (InetAddress address : Collections.list(each.getInetAddresses())) {
                    row.add(address.getHostAddress());
                }
                found.add(row.toArray(new String[0]));
            }
        }
        catch (java.net.SocketException e) {
            error("tap.myip: socket exception");
        }
        return found;
    }

    /**
     * The address of the network card the computer uses for its connections: connecting a UDP socket only looks up the
     * route, nothing is sent (192.0.2.1 is reserved for documentation). Null without a network.
     */
    private static String routed() {
        try (DatagramSocket socket = new DatagramSocket()) {
            socket.connect(new InetSocketAddress(InetAddress.getByAddress(new byte[] {(byte) 192, 0, 2, 1}), 9));
            return socket.getLocalAddress().getHostAddress();
        }
        catch (Exception e) {
            return null;
        }
    }
}
