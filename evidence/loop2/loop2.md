# Predict then measure: corpus/c3.csv

Images attempted: 23; outcomes: {'exited': 3, 'error': 1, 'no_tls_handshake': 1, 'measured': 17, 'no_listener': 1}

- cassandra:latest: ['exited']
- consul:latest: ['error']
- couchdb:latest: ['exited']
- kapacitor:latest: ['no_listener']
- mongo:latest: ['exited']
- zookeeper:latest: ['no_tls_handshake']

| Image | Port | P1 | P2 | P3 | Label | Locked v1 | Post-hoc v2 | Table (oracle) | Table (inferred) | Table (none) |
|---|---|---|---|---|---|---|---|---|---|---|
| arangodb:latest | 8529 | alert 40 | alert 40 | HRR→secp256r1 | incompatible | True | True | True (openssl>=3.5) | True (go>=1.24) | True (openssl>=3.5) |
| chronograf:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | False | False | None (no Go version in inventory) | False (openssl<3.5) | False (openssl<3.5) |
| couchbase:latest | 18091 | x25519 | x25519 | x25519 | classical | False | False | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| couchbase:latest | 18092 | x25519 | x25519 | x25519 | classical | False | False | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| drupal:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| flink:latest | 8081 | x25519 | x25519 | x25519 | classical | False | False | False (openssl<3.5) | False (jdk<25.0.5) | False (openssl<3.5) |
| joomla:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| kibana:9.2.0 | 5601 | x25519 | x25519 | x25519 | classical | False | False | False (el9-policy) | False (node<22.20) | False (el9-policy) |
| matomo:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| mediawiki:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| neo4j:latest | 7473 | X25519MLKEM768 | x25519 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (jdk>=25.0.5) | True (openssl>=3.5) |
| nextcloud:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| owncloud:latest | 443 | alert 40 | alert 40 | alert 40 | incompatible | False | False | False (openssl<3.5) | False (openssl<3.5) | False (openssl<3.5) |
| phpmyadmin:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| rethinkdb:latest | 8080 | alert 40 | alert 40 | HRR→secp256r1 | incompatible | False | False | False (openssl<3.5) | False (openssl<3.5) | False (openssl<3.5) |
| solr:latest | 8983 | X25519MLKEM768 | x25519 | x25519 | hybrid | False | False | False (openssl<3.5) | True (jdk>=25.0.5) | False (openssl<3.5) |
| tomee:latest | 8443 | X25519MLKEM768 | x25519 | x25519 | hybrid | False | True | True (jdk>=25.0.5) | True (jdk>=25.0.5) | False (openssl<3.5) |
| xwiki:latest | 8443 | X25519MLKEM768 | x25519 | x25519 | hybrid | True | True | None (no cdxgen CBOM (tool failed)) | None (no cdxgen CBOM (tool failed)) | None (no cdxgen CBOM (tool failed)) |

TLS endpoints measured: 18; hybrid 11, classical 4, incompatible 3.

| Predictor | Claims | Correct | Wrong | Abstained | Accuracy on claims (95% CI) | Correct of all endpoints (95% CI) | kappa |
|---|---|---|---|---|---|---|---|
| Baseline: always hybrid | 18 | 11 | 7 | 0 | 11/18 (39–80%) | 11/18 (39–80%) | 0.00 |
| Locked v1 | 18 | 14 | 4 | 0 | 14/18 (55–91%) | 14/18 (55–91%) | 0.56 |
| Post-hoc v2 | 18 | 15 | 3 | 0 | 15/18 (61–94%) | 15/18 (61–94%) | 0.66 |
| Defaults table, oracle | 16 | 12 | 4 | 2 | 12/16 (51–90%) | 12/18 (44–84%) | 0.48 |
| Defaults table, inferred | 17 | 13 | 4 | 1 | 13/17 (53–90%) | 13/18 (49–88%) | 0.49 |
| Defaults table, none | 17 | 11 | 6 | 1 | 11/17 (41–83%) | 11/18 (39–80%) | 0.27 |

Paired comparisons (exact McNemar, endpoints where both claim; first right & second wrong vs reverse):
- table-oracle vs post-hoc v2: n=16, 0 vs 2, p=0.500
- table-oracle vs always hybrid: n=16, 4 vs 1, p=0.375
- table-inferred vs always hybrid: n=17, 4 vs 1, p=0.375
- post-hoc v2 vs always hybrid: n=18, 6 vs 2, p=0.289
- table-oracle vs locked v1: n=16, 1 vs 2, p=1.000

Finding the servers that are NOT hybrid (the ones an operator must act on):
| Predictor | Non-hybrid found | Missed | Abstained on them | False alarms (hybrid flagged) |
|---|---|---|---|---|
| table-oracle | 4 of 7 | 3 | 0 | 1 |
| table-inferred | 4 of 7 | 3 | 0 | 1 |
| post-hoc v2 | 6 of 7 | 1 | 0 | 2 |
| locked v1 | 6 of 7 | 1 | 0 | 3 |
| always hybrid | 0 of 7 | 7 | 0 | 0 |

Misses:
- v1 on arangodb:latest:8529: predicted True, observed incompatible
- v2 on arangodb:latest:8529: predicted True, observed incompatible
- table-oracle on arangodb:latest:8529: predicted True, observed incompatible (row openssl>=3.5)
- table-inferred on arangodb:latest:8529: predicted True, observed incompatible (row go>=1.24)
- v1 on chronograf:latest:8443: predicted False, observed hybrid
- v2 on chronograf:latest:8443: predicted False, observed hybrid
- table-inferred on chronograf:latest:8443: predicted False, observed hybrid (row openssl<3.5)
- table-oracle on couchbase:latest:18091: predicted True, observed classical (row openssl>=3.5)
- table-inferred on couchbase:latest:18091: predicted True, observed classical (row openssl>=3.5)
- table-oracle on couchbase:latest:18092: predicted True, observed classical (row openssl>=3.5)
- table-inferred on couchbase:latest:18092: predicted True, observed classical (row openssl>=3.5)
- v1 on solr:latest:8983: predicted False, observed hybrid
- v2 on solr:latest:8983: predicted False, observed hybrid
- table-oracle on solr:latest:8983: predicted False, observed hybrid (row openssl<3.5)
- v1 on tomee:latest:8443: predicted False, observed hybrid
