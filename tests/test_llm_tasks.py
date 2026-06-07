from industrial_sales_agent.agents import FollowUpAgent
from industrial_sales_agent.models import CustomerProfile, FollowUpRequest, SalesStage


class StubLLMProvider:
    def generate_json(self, system_prompt: str, user_payload: dict, schema: dict | None = None) -> dict:
        assert "工业设备" in system_prompt
        assert user_payload["stage"] == "proposal"
        assert schema is not None
        return {
            "wechat_message": "LLM微信话术",
            "email_subject": "LLM邮件标题",
            "email_body": "LLM邮件正文",
            "call_opening": "LLM电话开场",
            "objection_response": "LLM异议回复",
            "next_step": "LLM下一步",
        }


def test_follow_up_agent_can_use_llm_provider() -> None:
    customer = CustomerProfile(company_name="测试客户", industry="食品加工", target_material="坚果")
    result = FollowUpAgent(llm_provider=StubLLMProvider()).run(
        FollowUpRequest(
            customer=customer,
            stage=SalesStage.proposal,
            last_touch="客户要求看报价。",
            objection="价格偏高",
        )
    )
    assert result.wechat_message == "LLM微信话术"
    assert result.next_step == "LLM下一步"
