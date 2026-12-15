# Server-side observer for Loop 3 (M8): bpftrace on the Docker VM kernel. Observer only: it never touches the
# target's configuration. Runs privileged with --pid=host (the targets themselves never do; see docker_ops.guard_run_args).
ARG BASE=alpine:3.22
FROM ${BASE}
RUN apk add --no-cache bpftrace binutils coreutils && bpftrace --version
