from src.property_archive import (
    InspectionReminder,
    MaintenanceRequest,
    TenantDocument,
    archive_decision,
)


def test_tenant_document_gets_the_full_pii_pattern_set() -> None:
    record = TenantDocument("lease.pdf", "Avery Chen", "lease")

    decision = archive_decision(record)

    assert decision.record_kind == "tenant_document"
    assert "account_number" in decision.patterns
    assert "unit_address" in decision.patterns


def test_workflow_records_share_the_expected_document_input() -> None:
    records = [
        MaintenanceRequest("request.pdf", "MR-1", "Avery Chen", "leak"),
        InspectionReminder("inspection.pdf", "Avery Chen", "2026-11-02"),
    ]

    assert [archive_decision(record).source_document for record in records] == [
        "request.pdf",
        "inspection.pdf",
    ]
