from __future__ import annotations

import html
import json
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .agents import CustomerIntelligenceAgent, DebriefAgent, FollowUpAgent
from .models import CustomerIntelligenceRequest, CustomerProfile, DebriefRequest, FollowUpRequest, SalesStage
from .providers import LocalDraftCRMProvider, OpenAIResponsesLLMProvider, WebsiteResearchProvider


STAGE_LABELS = {
    SalesStage.prospecting: "线索开发",
    SalesStage.first_contact: "首次触达",
    SalesStage.discovery: "需求诊断",
    SalesStage.sample_test: "样品测试",
    SalesStage.proposal: "方案报价",
    SalesStage.negotiation: "商务谈判",
    SalesStage.stalled: "停滞跟进",
    SalesStage.won: "已成交",
    SalesStage.lost: "已丢单",
}

RESULT_LABELS = {
    "customer_snapshot": "客户画像",
    "likely_pains": "可能痛点",
    "discovery_questions": "拜访问题",
    "technical_validation": "技术验证",
    "value_angles": "价值切入",
    "risks": "风险",
    "next_actions": "下一步动作",
    "crm_fields": "CRM字段",
    "summary_for_manager": "经理摘要",
    "missing_information": "缺失信息",
    "wechat_message": "微信话术",
    "email_subject": "邮件标题",
    "email_body": "邮件正文",
    "call_opening": "电话开场",
    "objection_response": "异议回复",
    "next_step": "下一步",
    "local_crm_draft": "本地草稿ID",
}


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def field(name: str, label: str, placeholder: str = "", required: bool = False) -> str:
    req = " required" if required else ""
    return f"""
      <label for="{name}">{esc(label)}</label>
      <input id="{name}" name="{name}" placeholder="{esc(placeholder)}"{req}>
    """


def textarea(name: str, label: str, placeholder: str = "", rows: int = 4) -> str:
    return f"""
      <label for="{name}">{esc(label)}</label>
      <textarea id="{name}" name="{name}" rows="{rows}" placeholder="{esc(placeholder)}"></textarea>
    """


def stage_select() -> str:
    options = "\n".join(
        f"<option value='{stage.value}'>{esc(STAGE_LABELS[stage])}</option>"
        for stage in SalesStage
    )
    return f"""
      <label for="stage">销售阶段</label>
      <select id="stage" name="stage">{options}</select>
    """


def common_customer_fields(prefix: str) -> str:
    return f"""
      <div class="field-grid">
        <div>{field("company", "客户公司", "例如：某食品加工企业", True)}</div>
        <div>{field("website", "客户官网", "https://example.com")}</div>
        <div>{field("industry", "行业", "食品加工 / 回收 / 矿业")}</div>
        <div>{field("location", "地区", "省市或国家")}</div>
      </div>
      {field("products", "产品/业务", "多个用逗号分隔，例如：坚果,冻干水果")}
      <div class="field-grid">
        <div>{field("material", "目标物料", "例如：坚果原料")}</div>
        <div>{field("current_process", "现有流程", "例如：人工挑选 + 普通色选")}</div>
      </div>
      {textarea("notes", "客户备注", "客户关注点、现场信息、你已知的背景", 3)}
      <input type="hidden" name="form_source" value="{esc(prefix)}">
    """


def list_items(value: object) -> str:
    if isinstance(value, list):
        return "".join(f"<li>{esc(item)}</li>" for item in value)
    if isinstance(value, dict):
        return "".join(
            f"<li><span class='kv-key'>{esc(key)}</span><span>{esc(item)}</span></li>"
            for key, item in value.items()
        )
    return f"<li>{esc(value)}</li>"


def result_section(title: str, content: object, severity: str = "") -> str:
    return f"""
      <section class="result-section {severity}">
        <h3>{esc(title)}</h3>
        <ul>{list_items(content)}</ul>
      </section>
    """


def render_result(title: str, payload: dict, mode: str = "default") -> str:
    sections = []
    for key, value in payload.items():
        label = RESULT_LABELS.get(key, key)
        severity = "risk" if key in {"risks", "missing_information"} else ""
        sections.append(result_section(label, value, severity))
    return f"""
      <aside class="result-panel">
        <div class="result-head">
          <div>
            <p class="eyebrow">输出结果</p>
            <h2>{esc(title)}</h2>
          </div>
          <span class="status-pill">{esc(mode)}</span>
        </div>
        <div class="result-content">
          {''.join(sections)}
        </div>
      </aside>
    """


def empty_result() -> str:
    return """
      <aside class="result-panel empty">
        <div class="result-head">
          <div>
            <p class="eyebrow">输出结果</p>
            <h2>等待输入</h2>
          </div>
          <span class="status-pill">草稿</span>
        </div>
        <div class="empty-state">
          <h3>从左侧选择一个销售任务</h3>
          <p>客户情报用于拜访准备，跟进话术用于推进下一步，销售复盘用于沉淀 CRM 字段。</p>
        </div>
      </aside>
    """


def base_page(result_html: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>工业销售 Agent</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Microsoft YaHei UI", "Segoe UI", Arial, sans-serif;
      color: #1b2430;
      background: #eef1f5;
      letter-spacing: 0;
    }}
    .app-shell {{
      min-height: 100vh;
      display: grid;
      grid-template-columns: 232px minmax(0, 1fr);
    }}
    .sidebar {{
      background: #17202a;
      color: #edf2f7;
      padding: 18px 14px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .brand h1 {{ margin: 0; font-size: 18px; font-weight: 700; }}
    .brand p {{ margin: 6px 0 0; color: #aebdcc; font-size: 12px; }}
    .nav a {{
      display: block;
      color: #d8e1ea;
      text-decoration: none;
      padding: 9px 10px;
      border-radius: 6px;
      font-size: 14px;
      margin-bottom: 4px;
    }}
    .nav a:hover {{ background: #253545; }}
    .guardrail {{
      margin-top: auto;
      color: #b9c6d3;
      font-size: 12px;
      line-height: 1.55;
      border-top: 1px solid #33475b;
      padding-top: 12px;
    }}
    .workspace {{
      min-width: 0;
      display: grid;
      grid-template-rows: auto minmax(0, 1fr);
    }}
    .topbar {{
      background: #ffffff;
      border-bottom: 1px solid #d7dde5;
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .topbar h2 {{ margin: 0; font-size: 18px; }}
    .topbar p {{ margin: 4px 0 0; color: #667085; font-size: 13px; }}
    .toolbar {{
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }}
    .badge {{
      border: 1px solid #cad3de;
      background: #f8fafc;
      color: #344054;
      padding: 6px 9px;
      border-radius: 6px;
      font-size: 12px;
      white-space: nowrap;
    }}
    main {{
      min-height: 0;
      display: grid;
      grid-template-columns: minmax(420px, 0.98fr) minmax(420px, 1.02fr);
      gap: 14px;
      padding: 14px;
    }}
    .task-column, .result-panel {{
      min-height: 0;
      overflow: auto;
    }}
    .task-stack {{
      display: grid;
      gap: 12px;
    }}
    .task-panel, .result-panel {{
      background: #fff;
      border: 1px solid #d7dde5;
      border-radius: 8px;
    }}
    .task-panel {{
      padding: 14px;
    }}
    .task-title {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 10px;
    }}
    .task-title h3 {{ margin: 0; font-size: 16px; }}
    .task-title p {{ margin: 4px 0 0; color: #667085; font-size: 12px; line-height: 1.45; }}
    .task-code {{
      color: #475467;
      background: #f3f6f9;
      border: 1px solid #dbe3eb;
      padding: 4px 7px;
      border-radius: 6px;
      font-size: 12px;
      white-space: nowrap;
    }}
    label {{
      display: block;
      margin: 8px 0 4px;
      color: #344054;
      font-size: 12px;
      font-weight: 600;
    }}
    input, textarea, select {{
      width: 100%;
      border: 1px solid #cbd5e1;
      background: #ffffff;
      color: #1b2430;
      border-radius: 6px;
      padding: 8px 9px;
      font: inherit;
      font-size: 13px;
      outline: none;
    }}
    input:focus, textarea:focus, select:focus {{
      border-color: #2f6f9f;
      box-shadow: 0 0 0 2px rgba(47, 111, 159, 0.14);
    }}
    textarea {{
      resize: vertical;
      min-height: 72px;
    }}
    .field-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }}
    .option-row {{
      display: flex;
      gap: 14px;
      flex-wrap: wrap;
      align-items: center;
      margin-top: 8px;
      color: #344054;
      font-size: 13px;
    }}
    .option-row input {{ width: auto; }}
    button {{
      margin-top: 10px;
      width: 100%;
      border: 0;
      border-radius: 6px;
      background: #2f6f9f;
      color: white;
      padding: 9px 12px;
      font: inherit;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
    }}
    button:hover {{ background: #245b83; }}
    .result-panel {{
      padding: 0;
    }}
    .result-head {{
      position: sticky;
      top: 0;
      z-index: 2;
      background: #ffffff;
      border-bottom: 1px solid #d7dde5;
      padding: 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .result-head h2 {{ margin: 0; font-size: 18px; }}
    .eyebrow {{
      margin: 0 0 4px;
      color: #667085;
      font-size: 12px;
    }}
    .status-pill {{
      color: #14532d;
      background: #dcfce7;
      border: 1px solid #bbf7d0;
      padding: 5px 8px;
      border-radius: 6px;
      font-size: 12px;
      white-space: nowrap;
    }}
    .result-content {{
      padding: 12px;
      display: grid;
      gap: 10px;
    }}
    .result-section {{
      border: 1px solid #e1e7ef;
      border-radius: 8px;
      padding: 12px;
      background: #fbfcfe;
    }}
    .result-section.risk {{
      background: #fff7ed;
      border-color: #fed7aa;
    }}
    .result-section h3 {{
      margin: 0 0 8px;
      font-size: 14px;
    }}
    .result-section ul {{
      margin: 0;
      padding-left: 18px;
    }}
    .result-section li {{
      margin: 5px 0;
      line-height: 1.55;
      font-size: 13px;
    }}
    .kv-key {{
      display: inline-block;
      min-width: 96px;
      color: #475467;
      font-weight: 700;
    }}
    .empty-state {{
      padding: 28px 18px;
      color: #52616f;
    }}
    .empty-state h3 {{
      margin: 0 0 8px;
      color: #1b2430;
      font-size: 16px;
    }}
    @media (max-width: 1080px) {{
      body {{ overflow-x: hidden; }}
      .app-shell {{ grid-template-columns: 1fr; }}
      .sidebar {{ display: none; }}
      .topbar {{ align-items: flex-start; flex-direction: column; }}
      .toolbar {{ width: 100%; }}
      main {{ grid-template-columns: 1fr; }}
      .task-column, .result-panel {{ overflow: visible; }}
      .field-grid {{ grid-template-columns: 1fr; }}
      .task-title {{ display: block; }}
      .task-code {{ display: inline-block; margin-top: 8px; }}
    }}
    @media (max-width: 480px) {{
      .topbar {{ padding: 12px 14px; }}
      .topbar h2 {{ font-size: 17px; }}
      .topbar p {{ font-size: 12px; }}
      .badge {{ font-size: 11px; padding: 5px 7px; }}
      main {{ padding: 10px; }}
      .task-panel {{ padding: 12px; }}
    }}
  </style>
</head>
<body>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <h1>工业销售 Agent</h1>
        <p>客户情报 · 跟进话术 · 销售复盘</p>
      </div>
      <nav class="nav">
        <a href="#intelligence">客户情报</a>
        <a href="#follow-up">跟进话术</a>
        <a href="#debrief">销售复盘</a>
      </nav>
      <div class="guardrail">只生成建议和草稿；不自动发消息，不自动报价，不自动写外部 CRM。</div>
    </aside>
    <div class="workspace">
      <header class="topbar">
        <div>
          <h2>销售工作台</h2>
          <p>面向工业设备、机器视觉、光选机场景的销售增强系统</p>
        </div>
        <div class="toolbar">
          <span class="badge">规则模板兜底</span>
          <span class="badge">支持 OpenAI</span>
          <span class="badge">本地草稿审核</span>
        </div>
      </header>
      <main>
        <div class="task-column">
          <div class="task-stack">
            {intelligence_form()}
            {follow_up_form()}
            {debrief_form()}
          </div>
        </div>
        {result_html or empty_result()}
      </main>
    </div>
  </div>
</body>
</html>"""


def intelligence_form() -> str:
    return f"""
      <form id="intelligence" class="task-panel" method="post" action="/intelligence">
        <div class="task-title">
          <div>
            <h3>客户情报</h3>
            <p>输入客户官网和已知背景，生成拜访准备。</p>
          </div>
          <span class="task-code">Research</span>
        </div>
        {common_customer_fields("intelligence")}
        <button type="submit">生成客户情报</button>
      </form>
    """


def follow_up_form() -> str:
    return f"""
      <form id="follow-up" class="task-panel" method="post" action="/follow-up">
        <div class="task-title">
          <div>
            <h3>跟进话术</h3>
            <p>按销售阶段生成微信、邮件和电话推进话术。</p>
          </div>
          <span class="task-code">Playbook</span>
        </div>
        {common_customer_fields("follow-up")}
        {stage_select()}
        {textarea("last_touch", "上次沟通", "客户说了什么、卡在哪里、你承诺了什么", 3)}
        {field("objection", "客户异议", "例如：价格偏高、担心误剔率")}
        {field("next_step", "下一步目标", "例如：约样品测试 / 安排报价说明会")}
        <div class="option-row">
          <label><input type="checkbox" name="save_draft" value="1"> 保存 CRM 草稿</label>
          <label><input type="checkbox" name="use_llm" value="1"> 使用 OpenAI LLM</label>
        </div>
        <button type="submit">生成跟进话术</button>
      </form>
    """


def debrief_form() -> str:
    return f"""
      <form id="debrief" class="task-panel" method="post" action="/debrief">
        <div class="task-title">
          <div>
            <h3>销售复盘</h3>
            <p>把拜访记录整理成 CRM 字段、风险和下一步动作。</p>
          </div>
          <span class="task-code">Debrief</span>
        </div>
        {common_customer_fields("debrief")}
        {stage_select()}
        {textarea("meeting_notes", "拜访/会议记录", "粘贴电话、拜访、会议或微信沟通记录", 6)}
        <button type="submit">生成销售复盘</button>
      </form>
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
                html_result = render_result("客户情报", result.model_dump(), "已生成")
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
                html_result = render_result("跟进话术", payload, "待审核")
            elif self.path == "/debrief":
                result = DebriefAgent().run(
                    DebriefRequest(
                        customer=customer_from_form(form),
                        stage=SalesStage(form_value(form, "stage", SalesStage.discovery.value)),
                        meeting_notes=form_value(form, "meeting_notes"),
                    )
                )
                html_result = render_result("销售复盘", result.model_dump(), "已生成")
            else:
                self.send_error(404)
                return
        except Exception as exc:
            html_result = f"<aside class='result-panel'><div class='result-head'><div><p class='eyebrow'>输出结果</p><h2>处理失败</h2></div><span class='status-pill'>错误</span></div><div class='empty-state'><p>{esc(exc)}</p></div></aside>"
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    run(host=args.host, port=args.port)
