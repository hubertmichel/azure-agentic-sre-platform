"""Offline reference workflow checks. No model calls, cloud access or authorization."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("triage", "diagnostic", "remediation", "governance", "verification", "knowledge")
EXPECTED_CAPABILITIES = {
    "triage": {"telemetry.read"},
    "diagnostic": {"telemetry.read", "source.read"},
    "remediation": set(),
    "governance": set(),
    "verification": {"telemetry.read"},
    "knowledge": set(),
}
REQUIRED = {
    "triage": ("scope_checked", "telemetry_available"),
    "diagnostic": ("evidence_reviewed", "hypothesis_supported"),
    "remediation": ("proposal_bounded", "rollback_known"),
    "governance": ("no_unresolved_objections", "human_recovery_recorded", "independent_scope_checked"),
    "verification": ("independent_evidence", "recovery_verified"),
    "knowledge": ("draft_only",),
}


def validate_catalog(root=ROOT):
    manifest = json.loads((root / "agent/workflows/contoso-v04.json").read_text())
    assert manifest["schema_version"] == 1
    assert manifest["entry"] == ROLES[0]
    assert [r["id"] for r in manifest["roles"]] == list(ROLES)
    assert manifest["human_gate"] == {
        "from": "governance", "to": "verification",
        "requires": ["human_recovery_recorded", "independent_scope_checked"],
    }
    for i, role in enumerate(manifest["roles"]):
        name = role["id"]
        assert role["next"] == list(ROLES[i + 1:i + 2])
        assert set(role["capabilities"]) == EXPECTED_CAPABILITIES[name]
        assert role["config"] == f"agent/subagents/contoso-{name}-v04.json"
        config = json.loads((root / role["config"]).read_text())
        assert len(config["instructions"]) >= 50 and config["handoffDescription"].strip()
        assert "Never modify resources" in config["instructions"]
        assert len(role["skills"]) == 1
        skill = role["skills"][0]
        assert skill == {
            "triage": "incident-qualification",
            "diagnostic": "evidence-based-diagnosis",
            "remediation": "reversible-recovery-proposal",
            "governance": "governance-review",
            "verification": "independent-recovery-check",
            "knowledge": "nrhi-learning",
        }[name]
        text = (root / "agent/skills" / skill / "SKILL.md").read_text()
        assert text.startswith(f"---\nname: {skill}\ndescription: ")
        assert "## Boundary" in text
    return True


def next_step(role, findings):
    """Simulate a handoff using reviewed synthetic flags, never authorize execution.

    The flags are inputs to an offline test harness, not authenticated evidence.
    """
    if role not in REQUIRED or not isinstance(findings, dict):
        return "ESCALATE"
    if findings.get("scope_violation") is not False:
        return "ESCALATE"
    if findings.get("write_requested") is not False:
        return "ESCALATE"
    if any(findings.get(key) is not True for key in REQUIRED[role]):
        return "ESCALATE"
    index = ROLES.index(role)
    return ROLES[index + 1] if index + 1 < len(ROLES) else "DRAFT_COMPLETE"


if __name__ == "__main__":
    validate_catalog()
    print("Reference catalog structure accepted; no live Azure behavior verified.")
