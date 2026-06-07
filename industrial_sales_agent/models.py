from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Literal


class SalesStage(str, Enum):
    prospecting = "prospecting"
    first_contact = "first_contact"
    discovery = "discovery"
    sample_test = "sample_test"
    proposal = "proposal"
    negotiation = "negotiation"
    stalled = "stalled"
    won = "won"
    lost = "lost"


class ModelMixin:
    def model_dump(self) -> dict:
        return asdict(self)  # type: ignore[arg-type]


@dataclass
class CustomerProfile(ModelMixin):
    company_name: str
    website: str | None = None
    industry: str | None = None
    location: str | None = None
    products: list[str] = field(default_factory=list)
    target_material: str | None = None
    current_process: str | None = None
    notes: str | None = None


@dataclass
class CustomerIntelligenceRequest(ModelMixin):
    customer: CustomerProfile
    objective: str = "准备首次拜访"


@dataclass
class CustomerIntelligenceResult(ModelMixin):
    customer_snapshot: list[str]
    likely_pains: list[str]
    discovery_questions: list[str]
    technical_validation: list[str]
    value_angles: list[str]
    risks: list[str]
    next_actions: list[str]


@dataclass
class FollowUpRequest(ModelMixin):
    customer: CustomerProfile
    stage: SalesStage
    last_touch: str
    objection: str | None = None
    desired_next_step: str = "约下一次沟通"
    tone: Literal["professional", "direct", "warm"] = "professional"


@dataclass
class FollowUpResult(ModelMixin):
    wechat_message: str
    email_subject: str
    email_body: str
    call_opening: str
    objection_response: str | None
    next_step: str


@dataclass
class DebriefRequest(ModelMixin):
    customer: CustomerProfile
    meeting_notes: str
    stage: SalesStage = SalesStage.discovery


@dataclass
class CRMFields(ModelMixin):
    need: str
    budget: str
    decision_chain: str
    technical_focus: str
    competitor: str
    timeline: str
    next_action: str


@dataclass
class DebriefResult(ModelMixin):
    crm_fields: CRMFields
    summary_for_manager: str
    risks: list[str]
    next_actions: list[str]
    missing_information: list[str]
