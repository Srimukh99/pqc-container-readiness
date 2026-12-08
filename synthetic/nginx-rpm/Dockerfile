ARG BASE=registry.access.redhat.com/ubi9/ubi:latest
FROM ${BASE}
RUN (dnf -y install nginx openssl || yum -y install nginx openssl) && (dnf clean all || yum clean all) \
 && openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 -subj /CN=target \
      -keyout /etc/pki/tls/private/s.key -out /etc/pki/tls/certs/s.crt \
 && printf 'server {\n listen 443 ssl;\n ssl_certificate /etc/pki/tls/certs/s.crt;\n ssl_certificate_key /etc/pki/tls/private/s.key;\n ssl_protocols TLSv1.3;\n return 200 "ok";\n}\n' > /etc/nginx/conf.d/tls.conf
EXPOSE 443
CMD ["nginx", "-g", "daemon off;"]
