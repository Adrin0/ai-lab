# Ollama for ARTEX: LXC 142 `ollama01` (Phase 4)

State: **deployed and verified 2026-12-03.** Design approved by the owner, with Ollama hosted on hadron's
RTX 2060 SUPER. It is not installed on the host itself: it runs in an unprivileged container on the AI zone.

## Layout

| Item | Value |
|---|---|
| Container | LXC 142 `ollama01`, Debian 13, unprivileged, nesting, 2 cores, 2 GiB + 512 MiB swap, 24 G, onboot 0 |
| Network | vmbr40 only, 10.10.40.20/24, gw/DNS 10.10.40.1 (OPNsense OPT1). IPv6 disabled (sysctl). SSH and postfix disabled/masked |
| GPU | `pct --dev0..3` = `/dev/nvidia0`, `/dev/nvidiactl`, `/dev/nvidia-uvm`, `/dev/nvidia-uvm-tools`, gid 44 (video), mode 0660 |
| Host driver | NVIDIA open kernel module 620.70.10 (DKMS, NVIDIA debian13 repo), `nvidia-driver-cuda`; nouveau/nova-core blacklisted; `infrastructure/proxmox/gpu/` (modules-load + udev) |
| CT driver libs | `libcuda1`, `libnvidia-ml1` 620.70.10-1 (must match the host driver exactly) |
| Ollama | v0.40.20 (`ollama-linux-amd64.tar.zst`, sha256 69b6063f… verified against the release's `sha256sum.txt`) in `/usr/local`, user `ollama`, unit `ollama.service` (this directory) |
| Model | `qwen2.5:7b` (qwen2, 7.6B, Q4_K_M), capabilities `completion`, `tools` |
| Settings | Ollama on 127.0.0.1:11435; context 32768; flash attention; KV cache q8_0; 1 parallel, 1 loaded model; **keep-alive -1 (resident)**, load timeout 15 m; `OLLAMA_NO_CLOUD=1`. `ollama-preload.service` loads and pins the model after each start (34 s after container start since the USB 3 fix; 2–4 min before) |
| Proxy | nginx `ollama-proxy.nginx.conf` on 10.10.40.20:11434: allow 10.10.40.10 only; POST `/v1/chat/completions`, GET `/v1/models`; everything else 403. Access log `/var/log/nginx/ollama-access.log` |
| Firewall | nftables `nftables.conf`: input policy drop; TCP 11434 and ICMP from 10.10.40.10 only |
| Internet | none. OPNsense toggle `MAINT_OLLAMA` (rules 121 DNS, 122 web to non-RFC1918), off by default |

## Verified (2026-12-03)

- Ollama log: CUDA, RTX 2060 SUPER, compute 7.5, 7.5 GiB available. `ollama ps`: 5.6 GB, **100% GPU**, context 32768.
  29/29 layers offloaded. GPU memory 5.4/8 GiB with the model loaded.
- Speed with the model loaded: 64.9 tokens/s generation, 864 tokens/s prompt processing (short prompt).
  A 20k-token prompt therefore takes roughly 25–30 s before the first output token. The first load took about 7 min
  because the ARTEX image build was saturating the host CPU. Expect seconds, not minutes, on an idle host.
- From VM 141 (10.10.40.10): `/v1/models` and `/v1/chat/completions` (POST) 200. `/api/tags`, `/api/pull`, `/api/delete` and GET on chat 403.
  Port 11435 and :22 dropped. The ARTEX container also reaches `/v1/models`.
- From ollama01 (12 checks, all PASS):
  - Blocked: OPNsense GUI/DNS, router, hadron 22/8006, Elastic 9200/5601, target 3000/22, internet, ARTEX UI.
  - Open: VM 141 :22 on L2. Login is refused anyway, because sshd there allows only `soc@192.168.1.45`.

## Operations

| Task | Command (from hadron) |
|---|---|
| Status | `pct exec 142 -- systemctl status ollama nginx`; `pct exec 142 -- env OLLAMA_HOST=127.0.0.1:11435 /usr/local/bin/ollama ps`; `nvidia-smi` |
| Change model | `artex_toggle.py MAINT_OLLAMA on` → `pct exec 142 -- env OLLAMA_HOST=127.0.0.1:11435 /usr/local/bin/ollama pull <model>` → `MAINT_OLLAMA off`; update ARTEX `ARTEX_LLM_MODEL` |
| Update Ollama | download + verify the tarball on hadron, `pct push`, extract to `/usr/local`, restart; re-run the verification above |
| Revert | `pct rollback 142 ollama-baseline` |
| Remove the host driver | `apt purge 'nvidia-*' 'libnvidia-*' libcuda1 firmware-nvidia-gsp`; remove `/etc/modules-load.d/nvidia-lxc.conf` and `/etc/udev/rules.d/70-nvidia-lxc.rules`; `update-initramfs -u`; reboot |
| Kernel update on hadron | DKMS rebuilds the module. Check `dkms status` and `nvidia-smi` after it, before starting LXC 142 |

PATH note: `pct exec` does not include `/usr/local/bin`. Use the full path to `ollama`.
