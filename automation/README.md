# Automation: ARTEX research environment

These scripts built the ARTEX environment, described in [docs/08](../docs/08-artex-research-environment.md). The copies here
are as they were run, with no secrets in them. Credentials are read at run time from a `secrets/` directory at the
repository root. `.gitignore` excludes that directory, and the scripts never print its contents.

| Path | What it does | Needs |
|---|---|---|
| `opnsense/opnapi.py` | Minimal OPNsense API client | `secrets/opnsense-apikey.txt` (`key=…`, `secret=…`) |
| `opnsense/artex_aliases.py` | Creates the host, port and network aliases | |
| `opnsense/artex_rules.py` | Creates the zone rules. Toggles are created disabled | |
| `opnsense/artex_nat.py` | Explicit outbound NAT for the AI and Targets zones | |
| `opnsense/artex_syslog.py` | Remote syslog destination → VM 102 UDP 5140 | |
| `opnsense/artex_toggle.py` | `artex_toggle.py <EXERCISE_ARTEX\|MAINT_AI\|MAINT_TGT\|MAINT_OLLAMA> on\|off` | |
| `elastic/kb.py` | Minimal Kibana and Elasticsearch client | `secrets/elastic.env`, and the stack CA copied to `infrastructure/elastic/ca.crt` (git-ignored; the file is `config/certs/ca/ca.crt` on VM 102) |
| `elastic/artex_fleet.py` | Creates or updates the two Fleet agent policies and their integrations | |
| `elastic/artex_pipelines.py` | `@custom` ingest pipelines: nginx `container.id` fix, and the pfSense `rule.id` → `rule.name` map. **Re-run after any OPNsense rule change** | |
| `elastic/artex_dashboard.py` | Data view, saved searches, Lens panels, dashboard. `--export <file>` writes the NDJSON | |
| `elastic/field_check.py` | Reports which fields are present in a data stream over a time window | |
| `targets/gx.sh` | `push`/`run` files and scripts in a VM through the QEMU guest agent (`VMID`, default 150). hadron has no network path into the lab | run on hadron |
| `targets/install-docker.sh` | Docker Engine from the official repository. Set `DOCKER_BIND_IP` to the address published ports bind to | |
| `artex/deploy-artex.sh` | Clones ARTEX at the pinned commit, generates `.env` on the VM, builds the images | run in VM 141 via `gx.sh` |
| `artex/sshd-restrict.sh` | sshd: key-only, no root, `AllowUsers` the mgmt VM only | |

All scripts are idempotent: they update an object that already exists instead of creating a duplicate.
They assume this repository's layout, with `secrets/` at the root.
