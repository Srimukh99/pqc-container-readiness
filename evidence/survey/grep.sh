#!/bin/bash
# Group-list API and default-setting hits per product, excluding tests, vendored code and docs.
P='SSL_CTX_set1_(groups|curves)(_list)?\b|SSL_set1_(groups|curves)(_list)?\b|SSL_CTX_set_tmp_ecdh\b|SSL_CTX_set_ecdh_auto\b|CurvePreferences|setNamedGroups|jdk\.tls\.namedGroups|ecdh_curves|ecdhCurve|supported_groups|ssl_ecdh_curve|ssl_groups|tls_kex|tls-groups|tls_groups|EcdhCurve|curve_preferences|curvePreferences|NamedGroup'
for d in src/*; do
  n=$(basename $d)
  grep -rInE "$P" "$d" --include=*.c --include=*.cc --include=*.cpp --include=*.h --include=*.go --include=*.java \
     --include=*.erl --include=*.hrl --include=*.lua --include=*.ts --include=*.js --include=*.py --include=*.rs --include=*.ex \
     --include=*.conf --include=*.yaml --include=*.yml --include=*.json \
     2>/dev/null | grep -viE '/(test|tests|testing|testdata|spec|vendor|third_party|thirdparty|3rdparty|deps|extra|docs?|examples?|node_modules|fixtures?)/|_test\.go|Test[A-Za-z]*\.java|\.test\.|\.spec\.' > hits/$n.txt
  echo "$n $(wc -l < hits/$n.txt)"
done
