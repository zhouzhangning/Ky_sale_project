from industrial_sales_agent.agents import CustomerIntelligenceAgent, DebriefAgent, FollowUpAgent
from industrial_sales_agent.models import CustomerIntelligenceRequest, CustomerProfile, DebriefRequest, FollowUpRequest, SalesStage
from industrial_sales_agent.providers import ResearchDocument


def sample_customer() -> CustomerProfile:
    return CustomerProfile(
        company_name="测试食品客户",
        industry="食品加工",
        products=["坚果"],
        target_material="坚果",
        current_process="人工挑选",
    )


def test_customer_intelligence_contains_discovery_questions() -> None:
    result = CustomerIntelligenceAgent().run(CustomerIntelligenceRequest(customer=sample_customer()))
    assert result.discovery_questions
    assert any("样品" in item for item in result.next_actions)


def test_follow_up_generates_channels() -> None:
    result = FollowUpAgent().run(
        FollowUpRequest(
            customer=sample_customer(),
            stage=SalesStage.discovery,
            last_touch="客户担心漏检和人工成本。",
            objection="价格偏高",
        )
    )
    assert "测试食品客户" in result.email_subject
    assert result.wechat_message
    assert result.objection_response is not None


def test_follow_up_uses_stage_playbook() -> None:
    result = FollowUpAgent().run(
        FollowUpRequest(
            customer=sample_customer(),
            stage=SalesStage.sample_test,
            last_touch="客户已经同意寄样品。",
            desired_next_step="确认样品清单和测试标准",
        )
    )
    assert "样品测试" in result.email_body
    assert "确认样品清单和测试标准" in result.wechat_message


def test_debrief_extracts_risks() -> None:
    result = DebriefAgent().run(
        DebriefRequest(
            customer=sample_customer(),
            meeting_notes="客户需求是降低漏检。客户关注检测率和产能。预算还没确认。",
        )
    )
    assert result.crm_fields.need
    assert result.risks
    assert result.next_actions


class StubResearchProvider:
    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        return [ResearchDocument(source="stub", title="客户官网", markdown="客户有坚果分选和异物检测需求。")]


def test_customer_intelligence_accepts_research_provider() -> None:
    result = CustomerIntelligenceAgent(research_provider=StubResearchProvider()).run(
        CustomerIntelligenceRequest(customer=sample_customer())
    )
    assert any("stub" in item for item in result.customer_snapshot)
