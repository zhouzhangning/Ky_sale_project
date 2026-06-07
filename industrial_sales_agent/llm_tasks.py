from __future__ import annotations

from .models import FollowUpRequest, FollowUpResult
from .providers import LLMProvider


FOLLOW_UP_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "wechat_message": {"type": "string"},
        "email_subject": {"type": "string"},
        "email_body": {"type": "string"},
        "call_opening": {"type": "string"},
        "objection_response": {"type": ["string", "null"]},
        "next_step": {"type": "string"},
    },
    "required": [
        "wechat_message",
        "email_subject",
        "email_body",
        "call_opening",
        "objection_response",
        "next_step",
    ],
}


def generate_follow_up_with_llm(
    provider: LLMProvider,
    request: FollowUpRequest,
    playbook: object,
) -> FollowUpResult:
    system_prompt = (
        "你是工业设备、机器视觉、光选机领域的技术销售助手。"
        "请根据销售阶段生成可直接给销售人员参考的跟进话术。"
        "必须遵守：不承诺未经样品测试验证的检测率、误剔率、产能或交期；"
        "不自动发送客户消息；涉及价格、合同、验收承诺必须提示人工确认；"
        "话术要具体、克制、适合 B2B 技术销售，不要营销口号。"
    )
    payload = {
        "customer": request.customer.model_dump(),
        "stage": request.stage.value,
        "last_touch": request.last_touch,
        "objection": request.objection,
        "desired_next_step": request.desired_next_step,
        "tone": request.tone,
        "stage_playbook": {
            "label": getattr(playbook, "label"),
            "goal": getattr(playbook, "goal"),
            "focus": getattr(playbook, "focus"),
            "recommended_next_step": getattr(playbook, "recommended_next_step"),
            "caution": getattr(playbook, "caution"),
        },
    }
    data = provider.generate_json(system_prompt, payload, FOLLOW_UP_SCHEMA)
    return FollowUpResult(
        wechat_message=str(data["wechat_message"]),
        email_subject=str(data["email_subject"]),
        email_body=str(data["email_body"]),
        call_opening=str(data["call_opening"]),
        objection_response=data.get("objection_response"),
        next_step=str(data["next_step"]),
    )
