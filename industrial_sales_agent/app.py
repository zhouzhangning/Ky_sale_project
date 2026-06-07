from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from .agents import CustomerIntelligenceAgent, DebriefAgent, FollowUpAgent
from .models import CustomerIntelligenceRequest, CustomerIntelligenceResult, DebriefRequest, DebriefResult, FollowUpRequest, FollowUpResult


app = FastAPI(title="Industrial Sales Agent", version="0.1.0")

intelligence_agent = CustomerIntelligenceAgent()
follow_up_agent = FollowUpAgent()
debrief_agent = DebriefAgent()


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return """
    <!doctype html>
    <html lang="zh-CN">
    <head>
      <meta charset="utf-8" />
      <title>工业销售 Agent</title>
      <style>
        body { font-family: "Microsoft YaHei", Arial, sans-serif; margin: 32px; line-height: 1.6; color: #1f2937; }
        code { background: #f3f4f6; padding: 2px 6px; border-radius: 4px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
        .card { border: 1px solid #d1d5db; border-radius: 8px; padding: 16px; }
      </style>
    </head>
    <body>
      <h1>工业销售 Agent</h1>
      <p>第一版提供客户情报、跟进话术、销售复盘三个 API。</p>
      <div class="grid">
        <div class="card"><h2>客户情报</h2><p><code>POST /api/intelligence</code></p></div>
        <div class="card"><h2>跟进话术</h2><p><code>POST /api/follow-up</code></p></div>
        <div class="card"><h2>销售复盘</h2><p><code>POST /api/debrief</code></p></div>
      </div>
      <p>接口文档：<a href="/docs">/docs</a></p>
    </body>
    </html>
    """


@app.post("/api/intelligence", response_model=CustomerIntelligenceResult)
def customer_intelligence(request: CustomerIntelligenceRequest) -> CustomerIntelligenceResult:
    return intelligence_agent.run(request)


@app.post("/api/follow-up", response_model=FollowUpResult)
def follow_up(request: FollowUpRequest) -> FollowUpResult:
    return follow_up_agent.run(request)


@app.post("/api/debrief", response_model=DebriefResult)
def debrief(request: DebriefRequest) -> DebriefResult:
    return debrief_agent.run(request)

