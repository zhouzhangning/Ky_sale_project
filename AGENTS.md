# AGENTS.md

本项目是工业设备销售 AI Agent 系统。任何 AI 工具参与开发前，必须先阅读本文件。

## 项目说明

- 项目名称：industrial-sales-agent
- 项目用途：面向工业设备、机器视觉、光选机等 B2B 技术销售，提供客户情报、跟进话术、销售复盘和 CRM 结构化记录。
- 目标用户：技术销售、售前工程师、销售经理。
- 当前阶段：MVP。
- 核心边界：只生成建议、文档和结构化记录，不自动发送客户消息，不自动修改外部 CRM，不自动报价给客户。

## 技术栈

- 语言：Python
- 后端：FastAPI
- 数据模型：Pydantic
- 存储：MVP 使用 Markdown/JSON；后续接 PostgreSQL/Twenty CRM
- 自动化：后续接 Activepieces 或 n8n
- AI：支持规则模板；后续通过环境变量接 OpenAI/Gemini/本地模型

## 常用命令

```powershell
python -m pip install -r requirements.txt
python -m pytest
python -m industrial_sales_agent.cli demo
uvicorn industrial_sales_agent.app:app --reload
```

## 业务规则

- 客户情报必须围绕工业销售实际问题：产线、物料、缺陷、产能、人工、良率、投诉、竞品、预算、决策链。
- 跟进话术必须区分场景：初次触达、拜访后、报价后、样品测试后、客户拖延、竞品比较。
- 销售复盘必须输出：客户需求、预算、决策人、影响人、技术关注点、竞品、风险、下一步动作。
- 技术方案不得承诺未经样品测试验证的检测率、误剔率、产能、稳定性。
- 涉及价格、合同、客户承诺、外部消息发送，必须人工确认。

## AI 系统演进规则

- 本项目经验先写入 `docs/ai-work-log.md`。
- 重复出现 2 次以上的问题，候选写入 `docs/project-memory.md`。
- 任何规则、经验、禁区写入通用 AI 开发系统前，必须先提出候选项并等待人工审核。
- 不把本项目特有业务规则回灌到通用系统，除非用户明确要求。

## Git 规则

- 修改前先看工作区状态。
- 不执行 `git reset --hard` 或覆盖用户改动。
- 不提交 `.env`、API Key、客户隐私数据。
- 提交信息说明变更目的和影响范围。

## 输出要求

完成任务后说明：

```text
改动摘要：
修改文件：
测试结果：
剩余风险：
需要人工确认：
```

