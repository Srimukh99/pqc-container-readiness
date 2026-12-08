ARG BASE=debian:trixie-slim
FROM ${BASE}
ARG CURVE_LINE=""
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends nginx openssl && rm -rf /var/lib/apt/lists/* \
 && openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 -subj /CN=target \
      -keyout /etc/ssl/private/s.key -out /etc/ssl/certs/s.crt \
 && rm -f /etc/nginx/sites-enabled/default \
 && printf 'server {\n listen 443 ssl;\n ssl_certificate /etc/ssl/certs/s.crt;\n ssl_certificate_key /etc/ssl/private/s.key;\n ssl_protocols TLSv1.3;\n %s\n return 200 "ok";\n}\n' "${CURVE_LINE}" > /etc/nginx/conf.d/tls.conf
EXPOSE 443
CMD ["nginx", "-g", "daemon off;"]
