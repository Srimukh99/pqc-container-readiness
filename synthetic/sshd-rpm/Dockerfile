ARG BASE=quay.io/centos/centos:stream10
FROM ${BASE}
RUN (dnf -y install openssh-server || yum -y install openssh-server) && (dnf clean all || yum clean all) \
 && ssh-keygen -A && mkdir -p /run/sshd
EXPOSE 22
CMD ["/usr/sbin/sshd", "-D", "-e"]
