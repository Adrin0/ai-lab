# Changelog

Notable changes to this repository. Dates are ISO 8601.

## 2026-12-05 (diagrams match the current guests)

### Changed

- README overview diagram simplified to the project's guests and zones only: no per-host addresses, no router,
  no reserved `vmbr20` SOC zone. `vmbr20`, `vmbr10` and `vmbr30` removed from the README, docs/01, docs/08 and
  infrastructure summaries. Deployment records (OPNsense console setup, firewall policy, validation results)
  still describe `vmbr20`, because it remains on the host as OPNsense's LAN interface.

### Removed

- Unused bridges `vmbr10` and `vmbr30` deleted from the Proxmox host (`/etc/network/interfaces`, backup
  `/root/interfaces.pre-vmbr10-30-removal.bak`, applied with `ifreload -a`) and from
  `infrastructure/proxmox/artex-bridges.interfaces`. The 2026-12-03 validation records still list them as tested then.
- README overview diagram redrawn from `qm list` / `pct list`: only VMs 100, 101, 102, 141, 150 and LXC 142,
  grouped by bridge, with the reserved `vmbr20` SOC zone. SOC endpoint rows removed from the README tables and
  deployment steps renumbered.
- `docs/01` data-flow diagram redrawn without the removed endpoints; it now shows the live telemetry sources
  (targets Elastic Agent through Fleet, OPNsense syslog). Component, network and verification tables updated.
- `infrastructure/README.md`, `docs/02`, `PROJECT_STATUS.md` and the Windows endpoint README note that VMs 103 and
  104 were removed. Their build files are kept for a rebuild.

## 2026-12-04 (ARTEX research environment)

### Added

- `docs/08-artex-research-environment.md`, with Mermaid diagrams of the topology and the telemetry flow. It covers:
  - the design rules
  - the guests and the firewall policy
  - telemetry, containment results and the emergency stop
  - resources, rollback, and the limitations and accepted risks
- `infrastructure/proxmox/`: bridge stanzas for `vmbr10`–`vmbr50`, cloud-init vendor data for VM 150, and NVIDIA module load and udev rules for the GPU container.
- `infrastructure/opnsense/`: the console setup and the design-time firewall policy, now with a note on how it differs from the applied rules.
- `infrastructure/artex-targets/`: Compose file with digest-pinned images, `env.example`, reset script, logrotate rule, control site, and the inventory.
- `infrastructure/elastic-agent/`: the monitoring design and its field verification, and the Kibana dashboard export.
- `infrastructure/ollama/`: systemd units, nginx allowlist proxy, nftables, and the README.
- `infrastructure/artex/`: the ARTEX deployment README. It lists the `.env` setting names only.
- `automation/`: the OPNsense, Fleet, ingest-pipeline and Kibana scripts, and the guest-agent helpers used for the deployment.
- `validation/`:
  - containment matrix and results (2026-12-03)
  - kill-switch test KS-TEST-001 (2026-12-04)
  - `probe-tests.sh`, which now takes the household test host and the host link-local address from environment variables
  - `killswitch-watch.sh`

### Changed

- README rewritten as a short guide to deployment and configuration: overview diagram, network, guests, deployment order, configuration (toggles, Elastic ports, access, secrets), validation. Detail stays in `docs/` and `infrastructure/`. The `check_docs.py` README sections are updated to match.
- `docs/01` and `infrastructure/README.md` describe OPNsense and the ARTEX zones. They also note that Fleet now has enrolled agents.

### Not included

These are left out on purpose:
- the VM 102 `soc_guard` ruleset, which lists household devices
- household device addresses and MAC addresses
- router and Wi-Fi extender details
- the private risk register and the implementation log
- all secrets

## 2026-12-04 (scope change)

### Changed

- Repository renamed from `soc-lab-docs` to **`ai-lab`**. It now covers infrastructure and deployment only.
- README rewritten for that scope: purpose, architecture, technology stack, lab setup, layout, and the relationship to ai-lab-experiments.
- PROJECT_STATUS keeps infrastructure items only, and known issue 11 is resolved.
- The screenshot checklist keeps rows 01–04.
- `scripts/check_docs.py` now reads the README sections and screenshot sets from a configuration block.
- `docs/02`: the git-ignored `winlogbeat.yml` is no longer linked. That link had been broken since it was added.

### Removed (moved to [ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments) at `d24e37f`, unchanged)

- `docs/03`–`07`, `docs/detections/`
- `detection-rules/`, `investigations/`, `results/`, `datasets/`, `templates/`
- `scripts/calc_metrics.py`, `scripts/Invoke-Det001AuthSimulation.ps1`
- `screenshots/{alert-tuning,eql,investigations,kql}/`

46 files in total. Each one was checked byte-for-byte against the ai-lab-experiments import commit before removal.

## 2026-11-17

### Changed

- Network diagrams in the README and `docs/01-lab-architecture.md` redrawn for the current
  virtual infrastructure: Windows endpoint as VM 104 `soc-win-ep` (192.168.1.62) on `vmbr0`,
  plus VM 100 `mgmt`, VM 101 `opnsense` (stopped, planned isolation), ports, and addresses.
- Architecture status, network, and verification tables updated: VM 103 now reaches Logstash
  on 5044; Windows telemetry from VM 104 and its `clean-baseline` snapshot are not verified.

## 2026-11-15 (infrastructure)

### Added

- `infrastructure/`: the Elastic 9.5.6 Compose stack on VM 102 (copied from the existing
  deployment), a Logstash service and Beats pipeline, setup scripts for the Logstash writer
  user and Filebeat templates, Filebeat config for the new Linux endpoint VM 103, and the
  Winlogbeat 9.5.6 config and manual steps for the Windows endpoint.

### Changed

- Architecture, telemetry, and setup docs now describe the deployed lab (VMs 102 and 103,
  Elastic 9.5.6 with security on) instead of the LXC / 7.17 design.

## 2026-11-15

### Added

- Repository structure, README, project status, and `.gitignore`.
- Documentation: lab architecture, telemetry configuration, KQL fundamentals, EQL detection engineering, alert tuning, purple team validation, lessons learned, screenshot checklist.
- Eight draft KQL hunting queries (KQL-01 to KQL-08). Untested.
- Six draft detections (DET-001 threshold, DET-002 to DET-006 EQL) with detection records. Untested.
- Tuning experiment plan DET-001 with an empty results file.
- Templates for investigations, detection records, tuning reports, ground truth, and alert labels.
- Scripts: `check_docs.py`, `calc_metrics.py`, `Invoke-Det001AuthSimulation.ps1` (untested draft).

### Notes

- No exercises run, no screenshots captured, no results measured.
- License not yet selected.
