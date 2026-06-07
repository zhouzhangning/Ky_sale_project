# 开源项目参考和提炼

本项目不直接复制某个开源项目，而是提炼高质量项目的架构思路，组合成适合工业设备销售的系统。

## 参考项目

| 项目 | 借鉴点 | 本项目落地 |
|---|---|---|
| Twenty CRM | CRM 数据底座、REST/GraphQL API、Webhook、自托管 | 不魔改源码，先通过 `crm_provider` 适配客户、联系人、商机、跟进记录 |
| Activepieces | Flow + Piece 的自动化编排，可扩展集成 | 本项目 API 保持无副作用，供 Activepieces/n8n 调用 |
| n8n | 工作流编排、Webhook、HTTP 节点、AI 流程模板 | 作为可选流程层，不进入核心代码 |
| Crawl4AI | 网页转 Markdown、结构化抽取、LLM 友好数据 | `research_provider` 统一返回客户网页 Markdown/摘要 |
| Firecrawl | 网页抓取和清洗 API | 作为 Crawl4AI 的替代 provider |
| SalesGPT | 销售阶段驱动对话，避免纯闲聊 | `SalesStage` + 场景化话术模板 |
| Vexa / anarlog | 会议转写、会议纪要、Markdown 沉淀 | 后续接 `transcript_provider`，输入销售会议文本到复盘 Agent |

## 关键设计原则

### 1. CRM 做事实源，Agent 做增强层

Twenty 这类 CRM 适合存事实：

- 客户
- 联系人
- 商机
- 跟进记录
- 自定义字段

Agent 不应该替代 CRM，而应该读取 CRM 上下文，生成建议和结构化草稿，再由人工确认写回。

### 2. Agent API 默认无副作用

本项目接口默认只返回结果，不自动：

- 发微信
- 发邮件
- 写 CRM
- 改报价
- 通知客户

原因：

销售场景风险高，自动执行容易造成客户误发、承诺错误、价格错误。

### 3. 工作流交给 Activepieces / n8n

本项目只提供清晰 API：

```text
POST /api/intelligence
POST /api/follow-up
POST /api/debrief
```

工作流平台负责：

```text
Webhook触发
读取CRM
调用Agent API
人工审批
写回CRM
发送提醒
```

### 4. 客户情报先转成 Markdown，再做分析

参考 Crawl4AI 的思路：

```text
客户官网/新闻/招聘
-> 干净 Markdown
-> 结构化客户情报
-> 拜访准备
```

不要直接把杂乱 HTML 塞给 LLM。

### 5. 销售话术必须有阶段

参考 SalesGPT 的阶段驱动思路。

本项目用 `SalesStage` 控制话术：

```text
prospecting
first_contact
discovery
sample_test
proposal
negotiation
stalled
won
lost
```

不同阶段输出不同策略，避免所有客户都用同一套话术。

当前已落地：

- `STAGE_PLAYBOOKS`
- `SalesStage`
- `FollowUpAgent`

跟进话术会根据不同阶段调整：

- 阶段目标
- 关注重点
- 下一步动作
- 风险提醒
- 异议回复逻辑

## 目标架构

```text
Twenty CRM
  |
Activepieces / n8n workflow
  |
Industrial Sales Agent API
  |-- Customer Intelligence Agent
  |-- Follow-up Agent
  |-- Debrief Agent
  |-- Proposal Assistant later
  |
Providers
  |-- CRM Provider: Twenty / Mock
  |-- Research Provider: Crawl4AI / Firecrawl / Manual
  |-- LLM Provider: OpenAI / Gemini / Local / RuleTemplate
  |-- Transcript Provider: Vexa / Local file
```

## MVP 保留的边界

第一版只做：

- 本地规则模板
- API
- CLI demo
- 测试
- provider 接口
- OpenAI Responses API 结构化输出 Provider

暂不做：

- Twenty 深度写入
- Activepieces/n8n 部署
- 自动邮件发送
- 自动报价
- 客户通知
