from __future__ import annotations

import argparse
import json

from .agents import CustomerIntelligenceAgent, DebriefAgent, FollowUpAgent
from .models import CustomerIntelligenceRequest, CustomerProfile, DebriefRequest, FollowUpRequest, SalesStage
from .providers import Crawl4AIResearchProvider, LocalDraftCRMProvider, OpenAIResponsesLLMProvider, WebsiteResearchProvider


def build_demo_customer() -> CustomerProfile:
    return CustomerProfile(
        company_name="某食品加工企业",
        website="https://example.com",
        industry="食品加工",
        location="江苏",
        products=["坚果", "冻干水果"],
        target_material="坚果原料",
        current_process="人工挑选 + 普通色选",
        notes="客户关注异物、霉变、产能和人工成本。",
    )


def run_demo() -> None:
    customer = build_demo_customer()
    intelligence = CustomerIntelligenceAgent().run(CustomerIntelligenceRequest(customer=customer))
    follow_up = FollowUpAgent().run(
        FollowUpRequest(
            customer=customer,
            stage=SalesStage.discovery,
            last_touch="客户说现在人工挑选压力大，但担心设备误剔率。",
            objection="担心价格高、误剔率高",
            desired_next_step="约样品测试",
        )
    )
    debrief = DebriefAgent().run(
        DebriefRequest(
            customer=customer,
            stage=SalesStage.discovery,
            meeting_notes="客户需求是降低坚果异物和霉变漏检。客户提到预算要老板确认，关注误剔率和产能。现场已有普通色选设备，效果一般。希望两周内看样品测试结果。",
        )
    )

    print("## 客户情报")
    print(json.dumps(intelligence.model_dump(), ensure_ascii=False, indent=2))
    print("\n## 跟进话术")
    print(json.dumps(follow_up.model_dump(), ensure_ascii=False, indent=2))
    print("\n## 销售复盘")
    print(json.dumps(debrief.model_dump(), ensure_ascii=False, indent=2))


def run_research(args: argparse.Namespace) -> None:
    customer = CustomerProfile(
        company_name=args.company,
        website=args.website,
        industry=args.industry,
        location=args.location,
        products=args.product or [],
        target_material=args.material,
        current_process=args.current_process,
        notes=args.notes,
    )
    research_provider = (
        Crawl4AIResearchProvider()
        if args.research_provider == "crawl4ai"
        else WebsiteResearchProvider()
    )
    agent = CustomerIntelligenceAgent(research_provider=research_provider)
    result = agent.run(CustomerIntelligenceRequest(customer=customer, objective=args.objective))
    print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))


def build_customer_from_args(args: argparse.Namespace) -> CustomerProfile:
    return CustomerProfile(
        company_name=args.company,
        website=getattr(args, "website", None),
        industry=getattr(args, "industry", None),
        location=getattr(args, "location", None),
        products=getattr(args, "product", None) or [],
        target_material=getattr(args, "material", None),
        current_process=getattr(args, "current_process", None),
        notes=getattr(args, "notes", None),
    )


def run_draft_follow_up(args: argparse.Namespace) -> None:
    customer = build_customer_from_args(args)
    llm_provider = OpenAIResponsesLLMProvider() if args.use_llm else None
    follow_up = FollowUpAgent(llm_provider=llm_provider).run(
        FollowUpRequest(
            customer=customer,
            stage=SalesStage(args.stage),
            last_touch=args.last_touch,
            objection=args.objection,
            desired_next_step=args.next_step,
        )
    )
    draft = LocalDraftCRMProvider().create_follow_up_draft(
        customer.company_name,
        {
            "type": "follow_up",
            "stage": args.stage,
            "result": follow_up.model_dump(),
            "human_review_required": True,
        },
    )
    print(json.dumps(draft, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("demo")

    research = subparsers.add_parser("research")
    research.add_argument("--company", required=True)
    research.add_argument("--website")
    research.add_argument("--industry")
    research.add_argument("--location")
    research.add_argument("--product", action="append")
    research.add_argument("--material")
    research.add_argument("--current-process")
    research.add_argument("--notes")
    research.add_argument("--objective", default="准备首次拜访")
    research.add_argument("--research-provider", choices=["website", "crawl4ai"], default="website")

    draft = subparsers.add_parser("draft-follow-up")
    draft.add_argument("--company", required=True)
    draft.add_argument("--stage", choices=[stage.value for stage in SalesStage], default=SalesStage.discovery.value)
    draft.add_argument("--last-touch", required=True)
    draft.add_argument("--objection")
    draft.add_argument("--next-step", default="约下一次沟通")
    draft.add_argument("--website")
    draft.add_argument("--industry")
    draft.add_argument("--location")
    draft.add_argument("--product", action="append")
    draft.add_argument("--material")
    draft.add_argument("--current-process")
    draft.add_argument("--notes")
    draft.add_argument("--use-llm", action="store_true")

    args = parser.parse_args()
    if args.command == "demo":
        run_demo()
    elif args.command == "research":
        run_research(args)
    elif args.command == "draft-follow-up":
        run_draft_follow_up(args)


if __name__ == "__main__":
    main()
