# 集成路线图

## 阶段 1：当前 MVP

目标：

- 用规则模板跑通客户情报、跟进话术、销售复盘。
- API 和 CLI 可用。
- Provider 接口先定义好。

当前 provider：

- `ManualResearchProvider`
- `MockCRMProvider`

## 阶段 2：接客户情报抓取

参考项目：

- Crawl4AI
- Firecrawl

当前已完成 MVP：

```text
WebsiteResearchProvider
Crawl4AIResearchProvider
```

特点：

- 使用 Python 标准库。
- 抓取客户官网 HTML。
- 去除 script/style 等无关内容。
- 输出 LLM 友好的可读文本。
- 抓取失败时回退为错误说明，不阻塞主流程。
- `Crawl4AIResearchProvider` 通过外部 runner 调用本地 Crawl4AI 环境。
- 主项目不强制安装 Crawl4AI，保持轻量可运行。

后续替换/增强：

```text
FirecrawlResearchProvider
```

流程：

```text
输入客户官网
-> 抓取页面
-> 转 Markdown
-> 提取客户业务、产品、场景、潜在需求
-> 交给 CustomerIntelligenceAgent
```

验收标准：

- 输入客户官网后，能输出客户画像和拜访问题。
- 抓取失败时能回退到手动备注，不阻塞主流程。

当前状态：WebsiteResearchProvider 和 Crawl4AIResearchProvider 已满足；Firecrawl 因本机缺 Docker 和管理员权限暂未部署。

## 阶段 3：接 Twenty CRM

参考项目：

- Twenty CRM

当前已完成 MVP：

```text
LocalDraftCRMProvider
```

作用：

- 生成本地 CRM 草稿。
- 写入 `data/runtime/crm_drafts.jsonl`。
- 状态固定为 `draft_only`。
- 明确要求人工审核。
- 不发送外部消息，不写外部 CRM。

后续新增：

```text
TwentyCRMProvider
```

读取：

- 公司
- 联系人
- 商机
- 历史跟进
- 自定义字段

写入策略：

- 第一版只创建草稿，不自动写正式记录。
- 写回 CRM 前需要人工确认。

验收标准：

- 能根据公司名读取 CRM 上下文。
- 能生成待确认的跟进记录草稿。

当前状态：本地草稿 MVP 已满足；Twenty API 尚未对接。

## 阶段 4：接 Activepieces / n8n

参考项目：

- Activepieces
- n8n

流程示例：

```text
Webhook: 新客户录入
-> 调用 /api/intelligence
-> 人工审核
-> 写入 Twenty CRM
-> 创建下次跟进任务
```

另一个流程：

```text
Webhook: 拜访记录提交
-> 调用 /api/debrief
-> 人工审核
-> 写入 CRM
-> 生成周报素材
```

验收标准：

- Agent API 可被工作流平台稳定调用。
- 所有外部写入都有人审节点。

## 阶段 5：接会议转写

参考项目：

- Vexa
- anarlog

新增：

```text
TranscriptProvider
```

流程：

```text
会议录音/会议链接
-> 转写
-> 摘要
-> DebriefAgent
-> CRM字段
```

验收标准：

- 输入会议文本后能稳定提取需求、预算、决策链、竞品、下一步动作。

## 阶段 6：接 LLM

新增：

```text
OpenAILLMProvider
GeminiLLMProvider
LocalLLMProvider
```

当前已完成 MVP：

```text
OpenAIResponsesLLMProvider
```

特点：

- 使用 OpenAI Responses API。
- 使用结构化 JSON 输出。
- 不依赖 OpenAI SDK，避免额外安装依赖。
- 没有 `OPENAI_API_KEY` 时不影响规则模板。
- 当前接入 `FollowUpAgent`，可通过 CLI `--use-llm` 启用。

原则：

- 仍保留规则模板作为兜底。
- LLM 输出必须是结构化 JSON。
- 涉及承诺、价格、发消息必须人工确认。

## 阶段 7：Web UI

当前已完成 MVP：

```text
industrial_sales_agent.web
run_web.ps1
```

特点：

- 使用 Python 标准库 HTTP 服务。
- 不依赖 FastAPI / Uvicorn。
- 三个工作区：客户情报、跟进话术、销售复盘。
- 跟进话术可保存为本地 CRM 草稿。
- 支持勾选 OpenAI LLM。

后续增强：

- 换成正式前端框架或 FastAPI 页面。
- 增加草稿审核列表。
- 增加客户记录列表。
- 增加知识库上传入口。
