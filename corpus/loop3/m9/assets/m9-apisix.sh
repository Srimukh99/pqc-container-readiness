set -eu
if [ -d /opt/bitnami/apisix/conf ]; then
    cd /opt/bitnami/apisix
    mkdir -p logs
else
    cd /usr/local/apisix
    mkdir -p conf logs
    export PATH="$PWD/bin:$PATH"
fi
cat > conf/config.yaml <<'YAML'
apisix:
  ssl:
    enable: true
    listen:
      - port: 8443
    fallback_sni: target
deployment:
  role: data_plane
  role_data_plane:
    config_provider: yaml
YAML
{
    echo 'ssls:'
    echo '  - id: "1"'
    echo '    snis: ["target"]'
    echo '    cert: |'
    sed 's/^/      /' /certs/s.crt
    echo '    key: |'
    sed 's/^/      /' /certs/s.key
    echo '#END'
} > conf/apisix.yaml
apisix init
exec openresty -p "$PWD" -c conf/nginx.conf -g "daemon off;"
