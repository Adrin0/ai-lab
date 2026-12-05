# Project Status

Last updated: 2026-12-05 (SOC endpoint VMs removed); infrastructure status as of 2026-11-15

## Summary

Infrastructure deployed on 2026-11-15: Elastic 9.5.6 (Elasticsearch, Kibana, Fleet Server,
Logstash) on VM 102 and a Linux endpoint on VM 103, files in [infrastructure/](infrastructure/README.md).
No endpoint is delivering events yet. No exercise has been run, no rule has been validated,
and no result has been measured.

*Update 2026-12-05:* the SOC endpoint VMs 103 and 104 are no longer on the host. Known issues 1, 3, 4, 6, 7, 8
and 12 and next actions 1–4 are on hold until the endpoints are rebuilt.

On 2026-12-04 exercise status (detection rules, tuning experiments, exercise screenshots) moved to
[ai-lab-experiments](https://github.com/Adrin0/ai-lab-experiments/blob/main/tracks/detection-engineering/PROJECT_STATUS.md).
This file tracks infrastructure only.

**ARTEX research environment (2026-12-03 to 2026-12-04):** deployed, with containment verified.

| Item | State |
|---|---|
| Containment: targets 30/30, AI 31/31, VM 141 re-run 31/31, Ollama 12/12 | Verified |
| Telemetry from targets and OPNsense in Elastic | Verified |
| Emergency stop layer 1 (KS-TEST-001), layers 2 and 3a | Verified |
| ARTEX panel egress-guard overlay | **Not enabled.** Planned next |
| ARTEX assessment runs | None. Each needs approval of its methodology |

Details: [docs/08](docs/08-artex-research-environment.md).

## Pending screenshots

`02-elastic-dashboard.png`, `03-agent-enrollment.png` and `04-windows-logs.png`. See [docs/screenshot-checklist.md](docs/screenshot-checklist.md).

## Known issues

Items 1–11 were found by read-only inspection on 2026-11-15, before deployment. Their state
was updated the same day after the deployment; each change names its evidence.

1. **Winlogbeat not delivering.** The Windows endpoint runs Winlogbeat 7.17.26 pointed at the old ELK address. *Update 2026-11-15:* the old LXC stack no longer exists; the new target is Logstash on `192.168.1.60:5044`, which needs Winlogbeat 9.5.6 ([steps](infrastructure/windows-endpoint/README.md)). Open.
2. ~~**Logstash may have no Winlogbeat branch.**~~ Resolved 2026-11-15: the new pipeline has one default output for every Beat plus a Winlogbeat branch for its routing pipeline (`infrastructure/elk/logstash/pipeline/beats.conf`, running and reloaded on VM 102).
3. **Winlogbeat ECS parsing.** In 9.x this is the `winlogbeat-9.5.6-routing` ingest pipeline, selected by Logstash. Open until `winlogbeat setup --pipelines` has run from the upgraded Windows endpoint.
4. **Index template may not apply.** Resolved for Filebeat (`source.ip` simulates as `ip` on `filebeat-9.5.6`, 2026-11-15). Open for Winlogbeat until its template is loaded.
5. ~~**Detection engine prerequisites not met.**~~ Resolved 2026-11-15: Elastic 9.5.6 runs with security, TLS and Kibana encryption keys; `POST /api/detection_engine/index` acknowledged and the privileges API reports `has_encryption_key: true`.
6. **PowerShell script block logging is not collected.** The new Winlogbeat config collects the channel; the Windows policy still has to be enabled. Open.
7. **Failed-logon auditing state unknown.** Checking `auditpol` needs an elevated prompt. Open.
8. **Linux authentication telemetry.** VM 103 has `/var/log/auth.log` (rsyslog), the Filebeat system module is configured, and its ingest pipelines are loaded. Delivery is blocked by issue 12. Open.
9. **Lab is not network-isolated.** The SOC guests share the home LAN bridge. Open for them. *Update 2026-12-04:* the ARTEX zones are isolated behind OPNsense ([docs/08](docs/08-artex-research-environment.md)).
10. **No license selected.**
11. ~~**Repository name differs from the planned `soc-detection-engineering`.**~~ Resolved 2026-12-04: the repository was renamed to `ai-lab` with infrastructure scope, and the exercises moved to `ai-lab-experiments`.
12. **VM 102 host firewall drops Logstash traffic.** The nftables allowlist `soc_guard` (`/etc/soc-guard.nft`) accepts 9200, 5601 and 8220 from listed admin hosts only, so `filebeat test output` from VM 103 times out on 5044. Proposed fix: a `beats` set (192.168.1.61, later the Windows endpoint) with `tcp dport 5044 ip saddr @beats accept`. Needs owner approval. Open.

## Next actions

1. Approve and apply the `soc_guard` change for 5044 (issue 12), then confirm `filebeat test output` passes on VM 103.
2. Generate a failed SSH login on VM 103 and confirm a parsed `system.auth` event in `filebeat-*` (KQL-07).
3. Upgrade the Windows endpoint to Winlogbeat 9.5.6 and run `setup --index-management --pipelines` (issues 1, 3, 4).
4. Inspect one Sysmon Event ID 1 document in Discover and record which fields exist.
5. Choose a license.
6. Decide whether to push to the GitHub remote.
7. After the push: enable the ARTEX panel egress-guard overlay and re-run the containment checks from VM 141.

## Evidence log

When new evidence arrives it is recorded here with its date, linked to its exercise, and the
related documents are updated. Earlier entries are not rewritten.

| Date | Evidence | Associated with | Recorded in |
|---|---|---|---|
| 2026-11-15 | `Get-Service` output: Sysmon64 and winlogbeat running | Lab setup steps 4, 5 | docs/01 |
| 2026-11-15 | Local `winlogbeat.yml` contents (sanitized) | Telemetry configuration | docs/02 |
| 2026-11-15 | Winlogbeat log: connection failures to Logstash | Known issue 1 | docs/01, docs/07 |
| 2026-11-15 | VM 102: existing Elastic 9.5.6 stack found and reused; Logstash added; `docker compose ps` all healthy; cluster green | Lab setup step 3 | docs/01, infrastructure/ |
| 2026-11-15 | Detection engine index created; privileges API `has_encryption_key: true` | Known issue 5 | docs/01 |
| 2026-11-15 | VM 103 created; Filebeat 9.5.6 `test config` OK; Filebeat template and system pipelines loaded | Lab setup steps 1, 4; known issues 4, 8 | docs/01, docs/02 |
| 2026-11-15 | `filebeat test output` from VM 103: dial timeout to 192.168.1.60:5044 (`soc_guard`) | Known issue 12 | docs/01, docs/02 |
| 2026-12-05 | `qm list` / `pct list`: guests are VMs 100, 101, 102, 141, 150 and LXC 142; VMs 103 and 104 absent | Summary update | README, docs/01, infrastructure/ |
