from pathlib import Path

from vyaparsetu.policies import (
    lint_paths,
    lint_text,
    load_policy_bundle,
)


def test_policy_bundle_loads_with_versions_and_units() -> None:
    bundle = load_policy_bundle()

    assert bundle.version_map == {
        "health": "health_v1",
        "warnings": "warnings_v1",
        "actions": "actions_v1",
        "claims": "claims_v1",
    }

    for policy in (bundle.health, bundle.warnings, bundle.actions):
        assert policy.thresholds
        for spec in policy.thresholds.values():
            assert spec.unit in {"days", "months", "percent", "paise", "count"}
            assert spec.value >= 0

    assert bundle.warnings.thresholds["watch_buffer_paise"].value == 1_000_000
    assert bundle.warnings.thresholds["watch_buffer_paise"].unit == "paise"
    assert bundle.actions.thresholds["min_action_items"].value == 3
    assert bundle.actions.thresholds["max_action_items"].value == 7
    assert set(bundle.claims.provenance_labels.keys()) == {
        "BOOKED",
        "VERIFIED_COMMITMENT",
        "MODEL_ESTIMATE",
        "HYPOTHETICAL",
    }


def test_claims_linter_catches_prohibited_phrases() -> None:
    bad_copy = "\n".join(
        [
            "Our model predicts a 4.2% probability of default for this MSME.",
            "Your guaranteed safe loan amount is Rs 5,00,000.",
            "Fraud detected in October invoices.",
            "Connected to live AA and live GSTN feeds.",
            "Achieves 96% real-world accuracy.",
        ]
    )
    violations = lint_text(bad_copy, file_path="demo_copy.tsx")
    rule_ids = {v.rule_id for v in violations}
    assert rule_ids == {
        "no_pd_claim",
        "no_safe_loan_claim",
        "no_fraud_claim",
        "no_live_connector_claim",
        "no_real_world_accuracy_claim",
    }


def test_claims_linter_supports_narrow_allowlist_and_disclaimers() -> None:
    safe_copy = "\n".join(
        [
            "Business-record stress indicators (not a probability of default).",
            "Synthetic data prototype — no live AA or GSTN integration.",
            "Example 'fraud detected' doc note. <!-- claims-lint: allow[no_fraud_claim] -->",
        ]
    )
    assert lint_text(safe_copy, file_path="safe_doc.md") == []


def test_claims_linter_rejects_mismatched_inline_allowlist() -> None:
    mismatched = "Fraud detected here. <!-- claims-lint: allow[no_pd_claim] -->"
    violations = lint_text(mismatched, file_path="bad_allow.md")
    assert len(violations) == 1
    assert violations[0].rule_id == "no_fraud_claim"


def test_repository_ui_and_docs_pass_claims_linter() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    targets = [
        repo_root / "frontend" / "src",
        repo_root / "docs",
        repo_root / "README.md",
    ]
    violations = lint_paths([t for t in targets if t.exists()])
    assert violations == []
