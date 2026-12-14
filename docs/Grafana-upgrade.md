# Grafana upgrades

## Legacy alerts

Grafana 12 rejects the old `[alerting] enabled = true` configuration. Users with custom legacy alerts should migrate them before upgrading to Grafana 12.

Use the **Simple Upgrade** method from Grafana's [Upgrade Alerting guide](https://grafana.com/docs/grafana/v10.4/alerting/set-up/migrating-alerts/):

1. Back up Grafana's internal database with `engine-backup`, including the `grafanadb` scope. This is `/var/lib/grafana/grafana.db`, separate from the DWH PostgreSQL database in the `dwhdb` scope.
2. While still on Grafana 10, update `/etc/grafana/grafana.ini` and set:
   ```ini
   [alerting]
   enabled = false

   [unified_alerting]
   enabled = true
   ```
3. Restart Grafana. Existing alert rules and notification channels are migrated automatically.
4. Verify the migrated alerts before upgrading to Grafana 12.

No alert-specific migration or additional restart is needed when there are no custom legacy alerts. The bundled dashboards contain no alert definitions.

## Dashboard migration

All 20 bundled dashboards have already been permanently migrated to classic dashboard JSON compatible with Grafana 10 and 12. The old Angular `graph` and `singlestat` panels are now React panel types, and `DS_OVIRT_DWH` is selected as the datasource.

`contrib/migrate_dashboards.py` is included as a reference utility for repeating that migration or migrating custom dashboards. It retrieves dashboards through Grafana's `v1beta1` migration API, restores each UID from `metadata.name`, and normalizes the datasource selection to `DS_OVIRT_DWH`. Run it against a disposable Grafana 12 instance, then validate the resulting JSON on both Grafana versions.

Grafana's migration metadata, such as `__requires`, is not required for provisioning. Queries, datasource definitions, variables, links, and panel configuration are preserved.
