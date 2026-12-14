// Lab TLS client: Go crypto/tls defaults (what Go drivers such as pgx and go-redis use). Lab only.
package main

import ("crypto/tls"; "fmt")

func main() {
	c, err := tls.Dial("tcp", "target:443", &tls.Config{InsecureSkipVerify: true})
	if err == nil { c.Close() }
	fmt.Println("handshake ended:", err)
}
