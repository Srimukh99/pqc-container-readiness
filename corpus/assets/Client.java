// Lab TLS client: Java's default JSSE settings (what JDBC drivers such as pgjdbc use). Trusts any cert; lab only.
import javax.net.ssl.*;
import java.security.cert.X509Certificate;
public class Client {
  public static void main(String[] a) throws Exception {
    TrustManager[] all = { new X509TrustManager() {
      public void checkClientTrusted(X509Certificate[] c, String t) {}
      public void checkServerTrusted(X509Certificate[] c, String t) {}
      public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; } } };
    SSLContext ctx = SSLContext.getInstance("TLS"); ctx.init(null, all, null);
    try (SSLSocket s = (SSLSocket) ctx.getSocketFactory().createSocket("target", 443)) { s.startHandshake(); }
    catch (Exception e) { System.out.println("handshake ended: " + e); }
  }
}
