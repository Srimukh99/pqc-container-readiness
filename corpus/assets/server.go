// Minimal TLS server for golang:* runtime images: crypto/tls defaults. Run: cd /tmp && go run /certs/server.go
package main

import (
	"crypto/tls"
	"log"
	"net/http"
)

func main() {
	cert, err := tls.LoadX509KeyPair("/certs/s.crt", "/certs/s.key")
	if err != nil {
		log.Fatal(err)
	}
	srv := &http.Server{Addr: ":8443", TLSConfig: &tls.Config{Certificates: []tls.Certificate{cert}},
		Handler: http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.Write([]byte("ok")) })}
	log.Fatal(srv.ListenAndServeTLS("", ""))
}
