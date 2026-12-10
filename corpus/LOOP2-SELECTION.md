# Loop 2 blind set: selection rule (written after the table freeze, commit 2466f52)

**Frame.** The 100 most-pulled Docker Official Images, from Docker Hub's API
(`/v2/repositories/library/?ordering=pull_count`, fetched 2026-12-10 ~16:40Z; 181 repositories exist).

**Rule.** Include an image if (1) its default process is a network server and (2) its own documentation describes a
way for that server to terminate TLS itself. Measure it with a certificate-only configuration (C2) unless it serves TLS
as shipped (C0). Exclude OS/base, language/runtime/build-tool and CLI images, servers that document TLS only through a
reverse proxy, and servers whose TLS needs a protocol-specific upgrade our client does not speak.
Images already measured with a TLS endpoint in loops 0-1 are not repeated; the two that failed to start in loop 1
(MongoDB, CouchDB) are retried with the configuration their error asked for. Nothing below was chosen for or against the
table; the table makes whatever claim (or abstention) its frozen rows give.

| Rank and image | Decision |
|---|---|
| 1 nginx, 2 memcached, 3 postgres, 6 redis, 10 mysql, 12 httpd, 13 rabbitmq, 15 traefik, 17 mariadb, 21 registry, 23 wordpress, 27 haproxy, 28 influxdb, 31 elasticsearch, 33 tomcat, 35 caddy, 36 eclipse-mosquitto, 39 vault, 43 kong, 50 nats, 54 percona, 62 jenkins, 88 jetty | already measured (loops 0-1) |
| 11 mongo, 57 couchdb | retried in loop 2 (failed to start in loop 1) |
| 29 consul, 30 nextcloud, 44 zookeeper, 45 solr, 46 neo4j, 48 cassandra, 55 kibana, 56 drupal, 61 chronograf, 65 matomo, 69 phpmyadmin, 71 flink, 72 couchbase, 73 joomla, 76 rethinkdb, 81 kapacitor, 83 owncloud, 85 mediawiki, 91 arangodb, 96 xwiki, 100 tomee | **included** |
| 4 busybox, 5 alpine, 7 ubuntu, 20 debian, 26 centos, 32 amazonlinux, 64 fedora, 86 rockylinux, 87 oraclelinux, 94 archlinux | excluded: OS/base |
| 8 python, 9 node, 18 golang, 19 openjdk, 22 ruby, 24 php, 34 maven, 41 eclipse-temurin, 47 gradle, 51 buildpack-deps, 52 composer, 53 perl, 59 rust, 60 amazoncorretto, 63 java, 70 adoptopenjdk, 75 groovy, 79 elixir, 80 erlang, 84 jruby, 89 mono, 90 clojure, 92 pypy, 93 swift, 95 ros, 97 gcc, 98 hylang | excluded: language/runtime/build tool |
| 14 docker, 16 hello-world, 38 bash, 74 swarm | excluded: CLI/tool |
| 25 sonarqube, 40 adminer, 42 ghost, 49 mongo-express, 67 sentry, 77 rocket.chat, 78 redmine, 82 odoo | excluded: TLS via reverse proxy only, or no native TLS |
| 37 telegraf, 58 logstash | excluded: agent/pipeline, no server listener by default |
| 66 teamspeak | excluded: no TLS |
| 68 nats-streaming | excluded: TLS only after a NATS protocol upgrade |
| 99 znc | excluded: TLS listener needs an interactive configuration |

The fetched list is `corpus/dockerhub-top100-2026-12-10.txt`. Kibana publishes no `latest` tag; we use 9.2.0, matching Elasticsearch.
Configurations: `corpus/c3.csv`, `corpus/assets/`.
