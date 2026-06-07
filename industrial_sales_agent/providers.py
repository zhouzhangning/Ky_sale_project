from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .models import CustomerProfile


@dataclass
class ResearchDocument:
    source: str
    title: str
    markdown: str


class ResearchProvider(Protocol):
    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        """Return LLM-friendly customer research documents."""


class CRMProvider(Protocol):
    def get_customer_context(self, company_name: str) -> dict:
        """Read CRM context. Implementations may call Twenty or another CRM."""

    def create_follow_up_draft(self, company_name: str, payload: dict) -> dict:
        """Create a draft record. Implementations must not send external messages."""


class LLMProvider(Protocol):
    def generate_json(self, system_prompt: str, user_payload: dict) -> dict:
        """Generate structured JSON output."""


class ManualResearchProvider:
    """MVP provider: convert user-provided customer notes into a research document."""

    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        notes = customer.notes or "暂无额外备注。"
        products = "、".join(customer.products) if customer.products else "未知"
        markdown = (
            f"# {customer.company_name}\n\n"
            f"- 行业：{customer.industry or '未知'}\n"
            f"- 地区：{customer.location or '未知'}\n"
            f"- 产品：{products}\n"
            f"- 目标物料：{customer.target_material or '未知'}\n"
            f"- 现有流程：{customer.current_process or '未知'}\n"
            f"- 备注：{notes}\n"
        )
        return [ResearchDocument(source="manual", title=customer.company_name, markdown=markdown)]


class MockCRMProvider:
    """MVP CRM provider. Real Twenty integration should implement the same interface."""

    def get_customer_context(self, company_name: str) -> dict:
        return {"company_name": company_name, "source": "mock", "records": []}

    def create_follow_up_draft(self, company_name: str, payload: dict) -> dict:
        return {"company_name": company_name, "draft": payload, "status": "draft_only"}

