# 工业销售 Agent

面向工业设备、机器视觉、光选机等 B2B 技术销售的 AI Agent MVP。

## 第一版能力

- 客户情报 Agent：根据客户公司、官网、行业和备注，生成拜访准备。
- 跟进话术 Agent：根据销售阶段和沟通记录，生成微信、邮件、电话话术。
- 销售复盘 Agent：把拜访记录整理成 CRM 字段、风险和下一步动作。
- API 服务：提供 `/api/intelligence`、`/api/follow-up`、`/api/debrief`。
- CLI demo：快速验证核心逻辑。

## 启动

```powershell
cd D:\test\industrial-sales-agent
python -m pip install -r requirements.txt
uvicorn industrial_sales_agent.app:app --reload
```

打开：

```text
http://127.0.0.1:8000
```

如果依赖暂时装不上，可以使用标准库 Web UI。当前 UI 是销售工作台布局，不依赖前端框架：

```powershell
D:\test\industrial-sales-agent\run_web.ps1
```

打开：

```text
http://127.0.0.1:8765
```

该界面包含：

- 客户情报
- 跟进话术
- 销售复盘
- 本地 CRM 草稿保存
- 桌面 / 移动端自适应布局
- 规则模板、OpenAI 和本地草稿状态提示

## 快速 demo

```powershell
python -m industrial_sales_agent.cli demo
```

## 客户官网情报

```powershell
python -m industrial_sales_agent.cli research --company 测试食品公司 --website https://example.com --industry 食品加工 --product 坚果 --material 坚果原料 --current-process 人工挑选 --notes 关注异物和产能
```

当前使用标准库实现轻量网页抓取，后续可替换为 Crawl4AI 或 Firecrawl Provider。

使用本地 Crawl4AI 抓取：

```powershell
$env:CRAWL4AI_PYTHON="D:\test\crawler-lab\.venv\Scripts\python.exe"
$env:CRAWL4AI_RUNNER="D:\test\crawler-lab\crawl4ai_fetch.py"
python -m industrial_sales_agent.cli research --company 测试食品公司 --website https://example.com --industry 食品加工 --research-provider crawl4ai
```

Crawl4AI 会通过外部 runner 调用，不会强制主项目安装重型爬虫依赖。

## 生成 CRM 跟进草稿

```powershell
python -m industrial_sales_agent.cli draft-follow-up --company 测试食品公司 --stage discovery --last-touch 客户担心误剔率和价格 --objection 价格偏高 --next-step 约样品测试 --industry 食品加工 --material 坚果原料
```

输出会保存为本地草稿：

```text
data/runtime/crm_drafts.jsonl
```

该文件只用于人工审核，不会自动发送消息或写入外部 CRM。

使用 OpenAI 结构化生成：

```powershell
$env:OPENAI_API_KEY="你的 key"
$env:OPENAI_MODEL="gpt-4.1-mini"
python -m industrial_sales_agent.cli draft-follow-up --company 测试食品公司 --stage proposal --last-touch 客户要求看报价 --objection 价格偏高 --next-step 安排报价说明会 --industry 食品加工 --material 坚果原料 --use-llm
```

没有 `OPENAI_API_KEY` 时不要加 `--use-llm`，系统会使用规则模板兜底。

## 测试

```powershell
python -m pytest
```

## 后续对接

- Twenty CRM：作为客户、联系人、商机和跟进记录底座。
- Activepieces / n8n：作为工作流编排。
- Crawl4AI / Firecrawl：作为客户官网和新闻抓取工具。
- OpenAI / Gemini / 本地模型：作为生成和分析后端。

## 安全边界

本项目只生成建议和结构化记录，不自动发送客户消息，不自动修改外部 CRM，不自动报价给客户。
