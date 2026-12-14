#!/usr/bin/env python3
"""Export classic dashboards after Grafana's v1beta1 panel migration.

Point this at a disposable Grafana 12 instance provisioned with the DWH
Dashboard JSON. The v0/legacy API still returns old panel types; v1beta1
returns the migrated classic model with React panel types.

Only the dashboard model is migrated. Metadata such as __requires is not
needed for provisioning: queries, datasource definitions, variables, links,
and panel configuration are what Grafana actually uses.
"""

import argparse
import base64
import json
import ssl
import urllib.parse
import urllib.request
from pathlib import Path


DEFAULT_SOURCE_DIR = Path(__file__).resolve().parents[1] / "packaging" / "conf" / "grafana-dashboards"


class GrafanaClient:
    def __init__(self, base_url, username, password, insecure=False):
        self.base_url = base_url.rstrip("/")
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        self.auth_header = f"Basic {credentials}"
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ssl._create_unverified_context() if insecure else None),
        )

    def get(self, path):
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            headers={"Authorization": self.auth_header},
        )
        with self.opener.open(request, timeout=30) as response:
            return json.load(response)


def source_dashboards(source_dir):
    dashboards = {}
    for path in sorted(source_dir.rglob("*.json")):
        with path.open(encoding="utf-8") as dashboard_file:
            uid = json.load(dashboard_file).get("uid")
        if uid:
            dashboards[uid] = path.relative_to(source_dir)
    return dashboards


def migrate(client, source_dir, output_dir):
    source = source_dashboards(source_dir)
    if not source:
        raise RuntimeError(f"No dashboard JSON files with UIDs found in {source_dir}")

    for search_entry in client.get("/api/search?type=dash-db&limit=100"):
        uid = search_entry["uid"]
        resource = client.get(
            f"/apis/dashboard.grafana.app/v1beta1/namespaces/default/dashboards/{urllib.parse.quote(uid, safe='')}"
        )
        spec = resource["spec"]
        spec["id"] = None
        spec["uid"] = resource["metadata"]["name"]
        for variable in spec.get("templating", {}).get("list", []):
            if variable.get("name") == "datasource" and variable.get("current", {}).get("value") == "default":
                # Migrated datasource objects expect a real UID, not the legacy label.
                variable["current"]["value"] = "DS_OVIRT_DWH"
        relative_path = source[uid]
        output_path = output_dir / relative_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as dashboard_file:
            json.dump(spec, dashboard_file, indent=2)
            dashboard_file.write("\n")
        print(relative_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="Grafana base URL, e.g. http://127.0.0.1:13000")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", required=True)
    parser.add_argument("--insecure", action="store_true", help="Disable TLS certificate verification")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    args = parser.parse_args()

    client = GrafanaClient(args.url, args.username, args.password, args.insecure)
    migrate(client, args.source_dir, args.output_dir)


if __name__ == "__main__":
    main()
