# 架构设计

## 总体架构

```text
Web UI / API / CLI
  |
Application Service
  |
Agent Layer
  |-- Customer Intelligence Agent
  |-- Follow-up Agent
  |-- Debrief Agent
  |
Provider Layer
  |-- LLM Provider: RuleTemplate / OpenAI / Gemini / Local
  |-- Research Provider: Manual / Crawl4AI / Firecrawl
  |-- CRM Provider: Mock / Twenty
  |-- Transcript Provider: Manual / Vexa / Local file
  |
Data Layer
  |-- JSON/Markdown MVP
  |-- Twenty CRM later
  |-- PostgreSQL later
```

## 第一版原则

- 先做可用的销售增强助手。
- 不先魔改 Twenty CRM。
- Agent 服务独立，后续通过 API 写入 Twenty。
- 自动化流程后续交给 Activepieces 或 n8n。
- 默认无副作用：只生成建议和草稿，外部写入或消息发送必须人工确认。
- 参考开源项目见 `docs/open-source-reference.md`。

## 开源项目提炼

- Twenty：作为 CRM 事实源，不作为 AI 逻辑承载层。
- Activepieces/n8n：作为流程编排层，不把工作流复杂度写进 Agent 核心。
- Crawl4AI/Firecrawl：作为客户网页情报抓取层，统一输出 Markdown 或结构化文本。
- SalesGPT：借鉴销售阶段驱动，不做无阶段的泛聊天。
- Vexa/anarlog：作为会议记录输入源，复盘 Agent 只吃转写文本。

## 模块

### 客户情报 Agent

输入：

- 公司名
- 官网
- 行业
- 客户备注
- 目标物料/产品

输出：

- 客户画像
- 可能痛点
- 拜访问题
- 技术验证点
- 价值切入点
- 风险点

### 跟进话术 Agent

输入：

- 当前销售阶段
- 上次沟通
- 客户异议
- 目标动作

输出：

- 微信话术
- 邮件话术
- 电话开场
- 异议回复
- 下一步建议

阶段控制：

```text
SalesStage -> StagePlaybook -> FollowUpAgent
```

每个阶段包含：

- 阶段标签
- 阶段目标
- 关注重点
- 推荐下一步
- 风险提醒

### 销售复盘 Agent

输入：

- 拜访记录
- 客户反馈
- 竞品信息

输出：

- CRM 字段
- 风险
- 下一步动作
- 给老板看的摘要
