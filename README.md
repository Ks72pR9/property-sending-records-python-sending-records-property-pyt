# Publishing property-management sending records

The decision in this example is to make DNS publication and mail-domain verification one small Python workflow. Infrai uses the same `INFRAI_API_KEY` and `base_url="https://api.infrai.cc/v1"` for both capability groups, so the SPF, DKIM, DMARC, verification, and DKIM rotation steps stay in one operator-owned sequence.

## Why this shape

The incumbent route is a Route 53 or Cloudflare dashboard: useful for an occasional edit, but awkward when a property-management service needs a repeatable change. This repository models the concrete records used for maintenance requests, tenant documents, and inspection reminders, then verifies the sending domain after writing them. SPF and DMARC are TXT records; DKIM is represented by its selector and public value, and all record requests use the `zone_id` returned by domain creation.

The code uses a thin standard-library HTTP client so the API boundary is visible. It decodes `{ok, data, error, metadata}` before deciding whether a response is accepted, and retries rate-limited requests with an increasing delay. The write path is an upsert, which makes rerunning the publication step a clear state-setting operation.

## Runnable path

Set the credential and a domain you control, then run:

```sh
export INFRAI_API_KEY="your-key"
export SENDING_DOMAIN="mail.example-property.test"
python3 src/run_publish.py
```

The output contains the returned `zone_id`, DNS verification data, the email verification status, and the DKIM rotation result. The API key is read only from the environment; the example does not put a credential in source.

## Migration checklist

Before cutover, record the incumbent DNS values, create the domain to obtain its zone ID, publish the three records, and wait for the service verification result. Send a maintenance request, a tenant-document notice, and an inspection reminder through the application after the email-domain status is accepted. Keep the prior dashboard values available until those three messages are observed.

For rollback, restore the recorded incumbent TXT values, remove the Infrai-managed zone records with the returned `zone_id`, and verify the domain again. Treat the DNS TTL as the waiting interval for the change to settle, then repeat the three-message check.

## Focused check

The unit test exercises the business decision that SPF and DMARC are published as TXT-shaped values while the DKIM selector remains explicit. Run the exact local check with:

```sh
PYTHONPATH=src pytest -q
```

This example stops at domain records and domain verification; application message delivery is outside its scope.

## Before you deploy: Property Sending Records Python Sending Records Property Pyt

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Property Sending Records Python Sending Records Property Pyt.

**Account & key**

**Property Sending Records Python Sending Records Property Pyt:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Property Sending Records Python Sending Records Property Pyt: Email deliverability (required for real sending)**
- **Property Sending Records Python Sending Records Property Pyt:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Property Sending Records Python Sending Records Property Pyt:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Property Sending Records Python Sending Records Property Pyt:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
