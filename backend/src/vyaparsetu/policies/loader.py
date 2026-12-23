import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

CONFIGS_DIR = Path(__file__).resolve().parent / "configs"

ThresholdUnit = Literal["days", "months", "percent", "paise", "count"]


class PolicyModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ThresholdSpec(PolicyModel):
    value: StrictInt = Field(ge=0)
    unit: ThresholdUnit
    description: str = Field(min_length=1)


class HealthPolicyConfig(PolicyModel):
    version: str = Field(pattern=r"^health_v\d+$")
    description: str = Field(min_length=1)
    thresholds: dict[str, ThresholdSpec] = Field(min_length=1)


class WarningsPolicyConfig(PolicyModel):
    version: str = Field(pattern=r"^warnings_v\d+$")
    description: str = Field(min_length=1)
    thresholds: dict[str, ThresholdSpec] = Field(min_length=1)


class ActionsPolicyConfig(PolicyModel):
    version: str = Field(pattern=r"^actions_v\d+$")
    description: str = Field(min_length=1)
    thresholds: dict[str, ThresholdSpec] = Field(min_length=1)
    categories: list[str] = Field(min_length=1)


class ProvenanceLabel(PolicyModel):
    label: str = Field(min_length=1)
    description: str = Field(min_length=1)


class ForbiddenClaimRule(PolicyModel):
    rule_id: str = Field(min_length=1)
    pattern: str = Field(min_length=1)
    suggestion: str = Field(min_length=1)


class ClaimsPolicyConfig(PolicyModel):
    version: str = Field(pattern=r"^claims_v\d+$")
    description: str = Field(min_length=1)
    provenance_labels: dict[str, ProvenanceLabel] = Field(min_length=4)
    synthetic_banner: str = Field(min_length=1)
    approved_claims: list[str] = Field(min_length=1)
    forbidden_rules: list[ForbiddenClaimRule] = Field(min_length=1)
    allowlist_patterns: list[str] = Field(default_factory=list)


class PolicyBundle(PolicyModel):
    health: HealthPolicyConfig
    warnings: WarningsPolicyConfig
    actions: ActionsPolicyConfig
    claims: ClaimsPolicyConfig

    @property
    def version_map(self) -> dict[str, str]:
        return {
            "health": self.health.version,
            "warnings": self.warnings.version,
            "actions": self.actions.version,
            "claims": self.claims.version,
        }


def _read_config(filename: str) -> dict[str, object]:
    raw = (CONFIGS_DIR / filename).read_text(encoding="utf-8")
    return json.loads(raw)  # type: ignore[no-any-return]


@lru_cache(maxsize=4)
def load_health_policy(version: str = "health_v1") -> HealthPolicyConfig:
    return HealthPolicyConfig.model_validate(_read_config(f"{version}.json"))


@lru_cache(maxsize=4)
def load_warnings_policy(version: str = "warnings_v1") -> WarningsPolicyConfig:
    return WarningsPolicyConfig.model_validate(_read_config(f"{version}.json"))


@lru_cache(maxsize=4)
def load_actions_policy(version: str = "actions_v1") -> ActionsPolicyConfig:
    return ActionsPolicyConfig.model_validate(_read_config(f"{version}.json"))


@lru_cache(maxsize=4)
def load_claims_policy(version: str = "claims_v1") -> ClaimsPolicyConfig:
    return ClaimsPolicyConfig.model_validate(_read_config(f"{version}.json"))


def load_policy_bundle() -> PolicyBundle:
    return PolicyBundle(
        health=load_health_policy(),
        warnings=load_warnings_policy(),
        actions=load_actions_policy(),
        claims=load_claims_policy(),
    )
