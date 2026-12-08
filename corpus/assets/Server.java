// Minimal TLS server for runtime images: JSSE defaults, PKCS#12 key from /certs. Run: java /certs/Server.java
import java.io.FileInputStream;
import java.security.KeyStore;
import javax.net.ssl.*;

public class Server {
    public static void main(String[] a) throws Exception {
        KeyStore ks = KeyStore.getInstance("PKCS12");
        ks.load(new FileInputStream("/certs/s.p12"), "changeit".toCharArray());
        KeyManagerFactory kmf = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        kmf.init(ks, "changeit".toCharArray());
        SSLContext ctx = SSLContext.getInstance("TLS");
        ctx.init(kmf.getKeyManagers(), null, null);
        SSLServerSocket ss = (SSLServerSocket) ctx.getServerSocketFactory().createServerSocket(8443);
        while (true) {
            try (SSLSocket s = (SSLSocket) ss.accept()) {
                s.startHandshake();
                s.getOutputStream().write("HTTP/1.0 200 OK\r\n\r\nok".getBytes());
            } catch (Exception e) { /* keep serving */ }
        }
    }
}
