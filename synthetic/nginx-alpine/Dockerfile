ARG BASE=alpine:3.23
FROM ${BASE}
RUN apk add --no-cache nginx openssl \
 && openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 -subj /CN=target \
      -keyout /etc/ssl/s.key -out /etc/ssl/s.crt \
 && mkdir -p /run/nginx /etc/nginx/http.d \
 && printf 'server {\n listen 443 ssl;\n ssl_certificate /etc/ssl/s.crt;\n ssl_certificate_key /etc/ssl/s.key;\n ssl_protocols TLSv1.3;\n return 200 "ok";\n}\n' > /etc/nginx/http.d/tls.conf
EXPOSE 443
CMD ["nginx", "-g", "daemon off;"]
