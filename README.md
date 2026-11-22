# Redact property documents before archive

Same shape as a store checkout: doc arrives, service picks what exits, archive gets PDF. This example maps that to maintenance requests, tenant docs, inspection reminders.

`InfraiPdfClient` hits `POST /v1/pdf/redact` with a single HTTP request. Infrai puts PDF redaction behind one API key — no extra vendor client to wire. Set `INFRAI_API_KEY` in env; source stays credential-free.

## The decision in code

`archive_decision` is the only boundary worth copying. It maps a typed property record to record kind, source doc, and exact PII pattern set. Tenant doc brings in `account_number`; the other two keep narrower sets. Client then sends just the documented `pdf` and `patterns` fields.

Client reads the `{ok, data, error, metadata}` envelope before parsing HTTP result. Business rejections turn into `InfraiError`. A 429 waits on `Retry-After` if present, then retries with backoff. Example prints the decision before archive call, so state is inspectable during migration.

## Run the local check

From repo root:

```bash
pytest -q
```

Expect two passing tests. Focused business input is a `TenantDocument`; its result includes `account_number` and `unit_address` in redaction patterns.

To exercise the service entry point with a real PDF reference:

```bash
INFRAI_API_KEY=your-key python3 -m src.property_archive
```

Sample doc reference is `data/maintenance-request.pdf`; replace with your archive flow's PDF value. Success response prints under `archived_pdf`.

## Moving off the in-house path

Run both paths on same small fixture set: one maintenance request, one tenant doc, one inspection reminder. Compare archived PDF refs and manually inspect a sample per record kind. Cutover checklist:

1. Confirm `INFRAI_API_KEY` in archive worker environment.
2. Run focused test command and a staging archive pass.
3. Confirm names, contact details, addresses, account numbers absent from archived output.
4. Switch archive worker to `archive_record` and keep old worker config for release window.

Rollback: stop sending new records through `archive_record`, route queue to in-house worker, leave archived PDFs untouched. Re-run same fixture comparison before next cutover.

## Files

`src/property_archive.py` holds typed records, decision function, HTTP client, runnable entry point. `tests/test_property_archive.py` checks business decision with pytest, no network needed.

## License

MIT

## Going to production: Property Document Redaction Python

Quick start above. Real deployment needs more: details below apply to Property Document Redaction Python.

**Account & key**

**Property Document Redaction Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when next feature needs storage or cron. Account setup and limits: https://docs.infrai.cc.

**Property Document Redaction Python: PDF**
- **Property Document Redaction Python:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.