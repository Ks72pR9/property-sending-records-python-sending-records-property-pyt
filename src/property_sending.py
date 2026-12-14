"""Publish the DNS and email verification state for a property-management domain."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url="https://api.infrai.cc/v1") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                query: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        for attempt in range(4):
            request = urllib.request.Request(
                url,
                data=body,
                method=method,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
                    retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read().decode("utf-8")
                retry_after = error.headers.get("Retry-After")
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429:
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                time.sleep(delay)
                continue
            return envelope
        raise RuntimeError("request retry limit reached")


@dataclass(frozen=True)
class PropertyWorkflow:
    domain: str
    spf: str
    dmarc: str
    dkim_name: str
    dkim_value: str


def build_workflow(domain: str) -> PropertyWorkflow:
    """Choose records for maintenance requests, tenant documents, and reminders."""
    return PropertyWorkflow(
        domain=domain,
        spf="v=spf1 include:mail.infrai.cc ~all",
        dmarc=f"v=DMARC1; p=quarantine; rua=mailto:dmarc@{domain}",
        dkim_name="infrai._domainkey",
        dkim_value="k=rsa; p=REPLACE_WITH_DKIM_PUBLIC_KEY",
    )


def publish(workflow: PropertyWorkflow, client: InfraiClient) -> dict[str, Any]:
    """Create the zone, publish three records, then verify both capability groups."""
    zone = client.request("POST", "/v1/dns/domain/add", {"domain": workflow.domain})
    zone_id = zone["data"]["zone_id"]
    records = [
        {"zone_id": zone_id, "record_type": "TXT", "name": workflow.domain, "content": workflow.spf, "ttl": 300},
        {"zone_id": zone_id, "record_type": "TXT", "name": "_dmarc", "content": workflow.dmarc, "ttl": 300},
        {"zone_id": zone_id, "record_type": "TXT", "name": workflow.dkim_name, "content": workflow.dkim_value, "ttl": 300},
    ]
    for record in records:
        client.request("PUT", "/v1/dns/record/upsert", record)
    verification = client.request("POST", "/v1/dns/domain/verify", {"domain": workflow.domain})
    email_verification = client.request("POST", "/v1/email/domain/verify", {"domain": workflow.domain})
    rotation = client.request("POST", f"/v1/email/domain/rotate_dkim/{workflow.domain}")
    return {
        "zone_id": zone_id,
        "dns_status": verification["data"],
        "email_status": email_verification["data"]["verification"]["status"],
        "dkim_rotation": rotation["data"],
    }


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    domain = os.environ.get("SENDING_DOMAIN", "mail.example-property.test")
    result = publish(build_workflow(domain), InfraiClient(key))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
