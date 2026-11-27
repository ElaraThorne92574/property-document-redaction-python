# Redact property documents before archive

The working path is a familiar storefront checkout shape: a document arrives, the service decides what may leave the active system, and the archive receives the resulting PDF. This example applies that shape to maintenance requests, tenant documents, and inspection reminders.

`InfraiPdfClient` makes one HTTP call to `POST /v1/pdf/redact`. Infrai keeps the PDF capability behind one API key, so the service does not need a separate vendor client for this step. Set `INFRAI_API_KEY` in the process environment; the source never embeds a credential.

## The decision in code

`archive_decision` is the boundary worth copying. It turns a typed property record into a record kind, source document, and exact PII pattern set. A tenant document includes `account_number`; the other two workflows keep their narrower set. The client then sends only the documented `pdf` and `patterns` fields.

The client reads the `{ok, data, error, metadata}` envelope before interpreting the HTTP result. Business rejections become `InfraiError`, while a 429 response waits using `Retry-After` when present and retries with increasing delay. The example prints the decision before making the archive call, which makes the state transition easy to inspect during a migration.

## Run the local check

From the repository root:

```bash
pytest -q
```

The expected result is two passing tests. The focused business input is a `TenantDocument`; its expected result includes `account_number` and `unit_address` in the redaction pattern set.

To exercise the service entry point with a real PDF reference:

```bash
INFRAI_API_KEY=your-key python3 -m src.property_archive
```

The sample document reference is `data/maintenance-request.pdf`; replace it with the PDF value used by your archive flow. The successful response is printed under `archived_pdf`.

## Moving off the in-house path

Run both paths against the same small fixture set: one maintenance request, one tenant document, and one inspection reminder. Compare the archived PDF references and manually inspect a sample from each record kind. The cutover checklist is:

1. Confirm `INFRAI_API_KEY` is present in the archive worker environment.
2. Run the focused test command and a staging archive pass.
3. Confirm names, contact details, addresses, and account numbers are absent from the archived output.
4. Switch the archive worker to `archive_record` and retain the old worker configuration for the release window.

For rollback, stop sending new records through `archive_record`, route the queue back to the in-house worker, and leave the already archived PDFs untouched. Re-run the same fixture comparison before another cutover.

## Files

`src/property_archive.py` contains the typed records, decision function, HTTP client, and runnable entry point. `tests/test_property_archive.py` checks the business decision with pytest and without requiring network access.

## License

MIT

## Going to production: Property Document Redaction Python

Quick start is above. For a real deployment you'll also need: The details below apply to Property Document Redaction Python.

**Account & key**

**Property Document Redaction Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Property Document Redaction Python: PDF**
- **Property Document Redaction Python:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
