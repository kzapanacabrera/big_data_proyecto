#!/usr/bin/env bash
set -euo pipefail

phase=${1:?Indica preparar, configurar o interfaces}
node=${2:?Indica vm1, vm2 o vm3}
account=bigdata-tunnel
state=/etc/bigdata-academico
key_home=/var/lib/bigdata-tunnel

case "$node" in
  vm1) local_ip=10.77.36.11; next_ip=10.77.36.12; prev_ip=10.77.36.13; next_host=26.114.70.108; next_port=2222; outgoing=41; incoming=43 ;;
  vm2) local_ip=10.77.36.12; next_ip=10.77.36.13; prev_ip=10.77.36.11; next_host=26.32.88.239; next_port=4444; outgoing=42; incoming=41 ;;
  vm3) local_ip=10.77.36.13; next_ip=10.77.36.11; prev_ip=10.77.36.12; next_host=26.198.56.191; next_port=2222; outgoing=43; incoming=42 ;;
  *) echo "VM desconocida: $node" >&2; exit 2 ;;
esac

case "$phase" in
  preparar)
    if ! getent passwd "$account" >/dev/null; then
      useradd --system --create-home --home-dir "$key_home" --shell /usr/sbin/nologin "$account"
    fi
    test "$(getent passwd "$account" | cut -d: -f6)" = "$key_home"
    install -d -m 0700 -o "$account" "$key_home/.ssh"
    if [ ! -s "$key_home/.ssh/id_ed25519" ]; then
      runuser -u "$account" -- ssh-keygen -q -t ed25519 -N '' -C "bigdata-$node" -f "$key_home/.ssh/id_ed25519"
    fi
    printf 'TunnelKey: '; cat "$key_home/.ssh/id_ed25519.pub"
    printf 'HostKey: '; cat /etc/ssh/ssh_host_ed25519_key.pub
    ;;
  interfaces)
    ip address replace "$local_ip/32" dev lo
    for id in "$outgoing" "$incoming"; do
      if ! ip tuntap show "tun$id" | grep -q "^tun$id:"; then
        ip tuntap add dev "tun$id" mode tun user "$account"
      fi
      ip link set dev "tun$id" mtu 1400 up
    done
    ip route replace "$next_ip/32" dev "tun$outgoing" src "$local_ip"
    ip route replace "$prev_ip/32" dev "tun$incoming" src "$local_ip"
    ;;
  configurar)
    input=${3:?Indica el directorio con las claves públicas}
    ssh-keygen -lf "$input/incoming.pub" >/dev/null
    ssh-keygen -lf "$input/next-host.pub" >/dev/null
    read -r incoming_type incoming_key _ < "$input/incoming.pub"
    read -r next_type next_key _ < "$input/next-host.pub"
    test "$incoming_type" = ssh-ed25519
    test "$next_type" = ssh-ed25519

    install -d -m 0755 "$state"
    install -m 0755 "$0" "$state/red-cluster.sh"
    umask 077
    printf 'no-agent-forwarding,no-port-forwarding,no-pty,no-user-rc,no-X11-forwarding,tunnel="%s" %s %s\n' "$incoming" "$incoming_type" "$incoming_key" > "$key_home/.ssh/authorized_keys"
    printf '[%s]:%s %s %s\n' "$next_host" "$next_port" "$next_type" "$next_key" > "$key_home/.ssh/known_hosts"
    chown "$account" "$key_home/.ssh/authorized_keys" "$key_home/.ssh/known_hosts"
    chmod 0600 "$key_home/.ssh/authorized_keys" "$key_home/.ssh/known_hosts"
    umask 022

    ssh_config=/etc/ssh/sshd_config.d/90-bigdata-tunnel.conf
    candidate=$(mktemp)
    trap 'rm -f -- "$candidate"' EXIT
    cat > "$candidate" <<'CONFIG'
Match User bigdata-tunnel
    AuthenticationMethods publickey
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    AllowTcpForwarding no
    AllowStreamLocalForwarding no
    PermitTunnel point-to-point
    MaxSessions 0
Match all
CONFIG
    if [ -e "$ssh_config" ]; then
      cmp -s "$candidate" "$ssh_config"
    else
      install -m 0644 "$candidate" "$ssh_config"
      if ! /usr/sbin/sshd -t; then
        rm -f -- "$ssh_config"
        exit 1
      fi
    fi
    /usr/sbin/sshd -t
    systemctl reload ssh

    cat > /etc/systemd/system/bigdata-interfaces.service <<UNIT
[Unit]
Description=Interfaces privadas del clúster Big Data
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=$state/red-cluster.sh interfaces $node

[Install]
WantedBy=multi-user.target
UNIT
    cat > /etc/systemd/system/bigdata-tunel.service <<UNIT
[Unit]
Description=Enlace SSH privado del clúster Big Data
Requires=bigdata-interfaces.service
After=bigdata-interfaces.service

[Service]
User=$account
ExecStart=/usr/bin/ssh -NT -F /dev/null -i $key_home/.ssh/id_ed25519 -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$key_home/.ssh/known_hosts -o ConnectTimeout=10 -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -w $outgoing:$outgoing -p $next_port $account@$next_host
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
    systemctl daemon-reload
    systemctl enable --now bigdata-interfaces.service
    systemctl enable bigdata-tunel.service
    ;;
  *) echo "Fase desconocida: $phase" >&2; exit 2 ;;
esac
