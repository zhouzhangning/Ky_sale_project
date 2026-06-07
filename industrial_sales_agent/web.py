from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .agents import CustomerIntelligenceAgent, DebriefAgent, FollowUpAgent
from .models import CustomerIntelligenceRequest, CustomerProfile, DebriefRequest, FollowUpRequest, SalesStage
from .providers import LocalDraftCRMProvider, OpenAIResponsesLLMProvider, WebsiteResearchProvider


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def as_list(value: object) -> str:
    if isinstance(value, list):
        return "\n".join(f"<li>{esc(item)}</li>" for item in value)
    if isinstance(value, dict):
        return "\n".join(f"<li><strong>{esc(k)}:</strong> {esc(v)}</li>" for k, v in value.items())
    return f"<li>{esc(value)}</li>"


def section(title: str, content: object) -> str:
    return f"<section><h2>{esc(title)}</h2><ul>{as_list(content)}</ul></section>"


def render_result(title: str, payload: dict) -> str:
    parts = [f"<div class='result'><h1>{esc(title)}</h1>"]
    for key, value in payload.items():
        label = {
            "customer_snapshot": "客户画像",
            "likely_pains": "可能痛点",
            "discovery_questions": "拜访问题",
            "technical_validation": "技术验证",
            "value_angles": "价值切入",
            "risks": "风险",
            "next_actions": "下一步动作",
            "crm_fields": "CRM字段",
            "summary_for_manager": "给老板看的摘要",
            "missing_information": "缺失信息",
        }.get(key, key)
        parts.append(section(label, value))
    parts.append("</div>")
    return "".join(parts)


def base_page(result_html: str = "") -> str:
    stages = "\n".join(f"<option value='{stage.value}'>{stage.value}</option>" for stage in SalesStage)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>工业销售 Agent</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Microsoft YaHei UI", Arial, sans-serif; color: #17202a; background: #f6f7f9; }}
    header {{ padding: 14px 20px; background: #17324d; color: white; }}
    header h1 {{ margin: 0; font-size: 20px; }}
    main {{ display: grid; grid-template-columns: minmax(360px, 520px) 1fr; gap: 16px; padding: 16px; min-height: calc(100vh - 54px); }}
    .panel, .result {{ background: white; border: 1px solid #d7dde5; border-radius: 8px; padding: 14px; }}
    .panel {{ overflow: auto; max-height: calc(100vh - 86px); }}
    .result {{ overflow: auto; max-height: calc(100vh - 86px); }}
    h2 {{ font-size: 16px; margin: 14px 0 8px; }}
    h3 {{ font-size: 15px; margin: 16px 0 8px; border-top: 1px solid #e5e7eb; padding-top: 12px; }}
    label {{ display: block; font-size: 13px; margin: 8px 0 4px; color: #374151; }}
    input, textarea, select {{ width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; font: inherit; }}
    textarea {{ min-height: 70px; resize: vertical; }}
    button {{ margin-top: 10px; width: 100%; padding: 9px 12px; border: 0; border-radius: 6px; background: #1f6feb; color: white; font: inherit; cursor: pointer; }}
    button.secondary {{ background: #455a64; }}
    .row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    ul {{ margin: 6px 0 12px 20px; padding: 0; }}
    li {{ margin: 4px 0; }}
    .note {{ font-size: 13px; color: #52616f; }}
    @media (max-width: 920px) {{ main {{ grid-template-columns: 1fr; }} .panel, .result {{ max-height: none; }} }}
  </style>
</head>
<body>
  <header><h1>工业销售 Agent</h1></header>
  <main>
    <div class="panel">
      <p class="note">只生成建议和草稿，不自动发送客户消息，不自动写外部 CRM。</p>

      <h3>客户情报</h3>
      <form method="post" action="/intelligence">
        {common_customer_fields()}
        <button type="submit">生成客户情报</button>
      </form>

      <h3>跟进话术</h3>
      <form method="post" action="/follow-up">
        {common_customer_fields()}
        <label>销售阶段</label><select name="stage">{stages}</select>
        <label>上次沟通</label><textarea name="last_touch"></textarea>
        <label>客户异议</label><input name="objection">
        <label>下一步目标</label><input name="next_step" value="约下一次沟通">
        <label><input type="checkbox" name="save_draft" value="1" style="width:auto"> 保存为本地 CRM 草稿</label>
        <label><input type="checkbox" name="use_llm" value="1" style="width:auto"> 使用 OpenAI LLM</label>
        <button type="submit">生成跟进话术</button>
      </form>

      <h3>销售复盘</h3>
      <form method="post" action="/debrief">
        {common_customer_fields()}
        <label>销售阶段</label><select name="stage">{stages}</select>
        <label>拜访/会议记录</label><textarea name="meeting_notes"></textarea>
        <button type="submit">生成销售复盘</button>
      </form>
    </div>
    <div>{result_html or "<div class='result'><h1>工作区</h1><p>填写左侧表单后，结果会显示在这里。</p></div>"}</div>
  </main>
</body>
</html>"""


def common_customer_fields() -> str:
    return """
    <label>客户公司</label><input name="company" required>
    <label>客户官网</label><input name="website" placeholder="https://example.com">
    <div class="row">
      <div><label>行业</label><input name="industry"></div>
      <div><label>地区</label><input name="location"></div>
    </div>
    <label>产品，多个用逗号分隔</label><input name="products">
    <label>目标物料</label><input name="material">
    <label>现有流程</label><input name="current_process">
    <label>备注</label><textarea name="notes"></textarea>
    """


def form_value(form: dict[str, list[str]], key: str, default: str = "") -> str:
    return form.get(key, [default])[0].strip()


def customer_from_form(form: dict[str, list[str]]) -> CustomerProfile:
    products = [item.strip() for item in form_value(form, "products").replace("，", ",").split(",") if item.strip()]
    return CustomerProfile(
        company_name=form_value(form, "company"),
        website=form_value(form, "website") or None,
        industry=form_value(form, "industry") or None,
        location=form_value(form, "location") or None,
        products=products,
        target_material=form_value(form, "material") or None,
        current_process=form_value(form, "current_process") or None,
        notes=form_value(form, "notes") or None,
    )


class IndustrialSalesAgentHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._send_html(base_page())

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        form = parse_qs(self.rfile.read(length).decode("utf-8", errors="ignore"))
        try:
            if self.path == "/intelligence":
                result = CustomerIntelligenceAgent(research_provider=WebsiteResearchProvider()).run(
                    CustomerIntelligenceRequest(customer=customer_from_form(form))
                )
                html_result = render_result("客户情报", result.model_dump())
            elif self.path == "/follow-up":
                llm_provider = OpenAIResponsesLLMProvider() if form_value(form, "use_llm") else None
                request = FollowUpRequest(
                    customer=customer_from_form(form),
                    stage=SalesStage(form_value(form, "stage", SalesStage.discovery.value)),
                    last_touch=form_value(form, "last_touch"),
                    objection=form_value(form, "objection") or None,
                    desired_next_step=form_value(form, "next_step", "约下一次沟通"),
                )
                result = FollowUpAgent(llm_provider=llm_provider).run(request)
                payload = result.model_dump()
                if form_value(form, "save_draft"):
                    draft = LocalDraftCRMProvider().create_follow_up_draft(
                        request.customer.company_name,
                        {"type": "follow_up", "stage": request.stage.value, "result": payload, "human_review_required": True},
                    )
                    payload["local_crm_draft"] = draft["id"]
                html_result = render_result("跟进话术", payload)
            elif self.path == "/debrief":
                result = DebriefAgent().run(
                    DebriefRequest(
                        customer=customer_from_form(form),
                        stage=SalesStage(form_value(form, "stage", SalesStage.discovery.value)),
                        meeting_notes=form_value(form, "meeting_notes"),
                    )
                )
                html_result = render_result("销售复盘", result.model_dump())
            else:
                self.send_error(404)
                return
        except Exception as exc:
            html_result = f"<div class='result'><h1>处理失败</h1><p>{esc(exc)}</p></div>"
        self._send_html(base_page(html_result))

    def _send_html(self, html_text: str) -> None:
        body = html_text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), IndustrialSalesAgentHandler)
    print(f"Industrial Sales Agent UI: http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
