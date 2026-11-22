"""Archive property records after removing personally identifying text."""

from __future__ import annotations

import json
import os
import time
import base64
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business response returned in the Infrai envelope."""

    def __init__(self, code: str, detail: Mapping[str, Any], status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class MaintenanceRequest:
    document: str
    request_id: str
    tenant_name: str
    issue: str


@dataclass(frozen=True)
class TenantDocument:
    document: str
    tenant_name: str
    document_type: str


@dataclass(frozen=True)
class InspectionReminder:
    document: str
    tenant_name: str
    inspection_date: str


PropertyRecord = MaintenanceRequest | TenantDocument | InspectionReminder


@dataclass(frozen=True)
class ArchiveDecision:
    record_kind: str
    source_document: str
    patterns: tuple[str, ...]


class InfraiPdfClient:
    """Small REST client with envelope-first response handling."""

    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    @classmethod
    def from_environment(cls) -> "InfraiPdfClient":
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise ValueError("INFRAI_API_KEY is required")
        return cls(key)

    def redact(self, pdf: str, patterns: Sequence[str]) -> Mapping[str, Any]:
        # Canonical request: POST /v1/pdf/redact
        pdf_path = Path(pdf)
        pdf_value = (
            base64.b64encode(pdf_path.read_bytes()).decode("ascii")
            if pdf_path.is_file()
            else pdf
        )
        body = json.dumps({"pdf": pdf_value, "patterns": list(patterns)}).encode("utf-8")
        request = Request(
            f"{self._base_url}/v1/pdf/redact",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
                if status == 429 and attempt < 2:
                    retry_after = error.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(
                    str(envelope.get("error", {}).get("code", "HTTP_ERROR")),
                    envelope.get("error", {}),
                    status,
                )
            except URLError as error:
                raise ConnectionError(f"Infrai request failed: {error.reason}") from error

            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope.get("data", {})
        raise RuntimeError("redaction request did not complete")


def archive_decision(record: PropertyRecord) -> ArchiveDecision:
    """Choose the PII patterns for each property workflow before the API call."""
    if isinstance(record, MaintenanceRequest):
        kind = "maintenance_request"
        patterns = ("tenant_name", "phone", "email", "unit_address")
    elif isinstance(record, TenantDocument):
        kind = "tenant_document"
        patterns = ("tenant_name", "phone", "email", "unit_address", "account_number")
    else:
        kind = "inspection_reminder"
        patterns = ("tenant_name", "phone", "email", "unit_address")
    return ArchiveDecision(kind, record.document, patterns)


def archive_record(client: InfraiPdfClient, record: PropertyRecord) -> Mapping[str, Any]:
    decision = archive_decision(record)
    return client.redact(decision.source_document, decision.patterns)


def main() -> None:
    client = InfraiPdfClient.from_environment()
    record = MaintenanceRequest(
        document="data/maintenance-request.pdf",
        request_id="MR-1042",
        tenant_name="Avery Chen",
        issue="Kitchen faucet leak",
    )
    decision = archive_decision(record)
    print(json.dumps({"decision": decision.__dict__}, indent=2))
    result = archive_record(client, record)
    print(json.dumps({"archived_pdf": result}, indent=2))


if __name__ == "__main__":
    main()
