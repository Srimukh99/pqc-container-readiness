// Second, independent TLS client (Go crypto/tls, no OpenSSL): offers X25519MLKEM768 then X25519 (like probe P1),
// completes the handshake, prints {"curve":..., "version":..., "error":...}. Lab only; trusts any certificate.
// Usage: goprobe <host> <port> <none|postgres|mysql>
package main

import (
	"crypto/tls"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"os"
	"time"
)

type out struct {
	Curve   string `json:"curve"`
	CurveID uint16 `json:"curve_id"`
	Version string `json:"version"`
	Error   string `json:"error,omitempty"`
}

func preTLS(c net.Conn, mode string) error {
	switch mode {
	case "postgres":
		if _, err := c.Write([]byte{0, 0, 0, 8, 0x04, 0xd2, 0x16, 0x2f}); err != nil {
			return err
		}
		b := make([]byte, 1)
		if _, err := io.ReadFull(c, b); err != nil {
			return err
		}
		if b[0] != 'S' {
			return fmt.Errorf("postgres refused SSLRequest: %q", b[0])
		}
	case "mysql":
		h := make([]byte, 4)
		if _, err := io.ReadFull(c, h); err != nil {
			return err
		}
		n := int(h[0]) | int(h[1])<<8 | int(h[2])<<16
		if _, err := io.ReadFull(c, make([]byte, n)); err != nil {
			return err
		}
		p := make([]byte, 32)
		binary.LittleEndian.PutUint32(p[0:], 0x0200|0x0800|0x8000)
		binary.LittleEndian.PutUint32(p[4:], 16777216)
		p[8] = 33
		if _, err := c.Write(append([]byte{32, 0, 0, 1}, p...)); err != nil {
			return err
		}
	}
	return nil
}

func main() {
	host, port, mode := os.Args[1], os.Args[2], os.Args[3]
	o := out{}
	defer func() { b, _ := json.Marshal(o); fmt.Println(string(b)) }()
	c, err := net.DialTimeout("tcp", net.JoinHostPort(host, port), 10*time.Second)
	if err != nil {
		o.Error = err.Error()
		return
	}
	defer c.Close()
	c.SetDeadline(time.Now().Add(20 * time.Second))
	if err := preTLS(c, mode); err != nil {
		o.Error = err.Error()
		return
	}
	t := tls.Client(c, &tls.Config{InsecureSkipVerify: true, MinVersion: tls.VersionTLS13,
		CurvePreferences: []tls.CurveID{tls.X25519MLKEM768, tls.X25519}})
	if err := t.Handshake(); err != nil {
		o.Error = err.Error()
		return
	}
	cs := t.ConnectionState()
	o.CurveID = uint16(cs.CurveID)
	o.Curve = cs.CurveID.String()
	o.Version = tls.VersionName(cs.Version)
}
