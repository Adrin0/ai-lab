cat > /etc/ssh/sshd_config.d/60-artex.conf <<'C'
# ARTEX VM 141: SSH only from the mgmt VM (192.168.1.45, via OPNsense rule, source not NATed); key-only
AllowUsers soc@192.168.1.45
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
C
sshd -t && systemctl reload ssh && echo reloaded
sshd -T 2>/dev/null | grep -E '^(allowusers|passwordauthentication|permitrootlogin)'
