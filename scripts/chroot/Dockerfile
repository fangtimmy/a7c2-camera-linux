FROM --platform=linux/arm64 debian:bookworm

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    xfce4 xfce4-terminal xvfb x11vnc dbus-x11 xauth x11-utils x11-xserver-utils \
    fonts-dejavu-core icewm xterm procps iproute2 net-tools ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY start-xfce.sh /usr/local/bin/start-xfce.sh
RUN chmod 755 /usr/local/bin/start-xfce.sh \
 && x11vnc -storepasswd a7c2 /etc/x11vnc.pass

CMD ["/bin/true"]
