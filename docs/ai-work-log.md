# AI Work Log

## 2026-06-07

- 初始化工业销售 Agent MVP 项目。
- 接入项目级 AI 开发规则。
- 规划客户情报、跟进话术、销售复盘三个核心模块。
- 增加 `WebsiteResearchProvider`，用标准库抓取客户官网并转为可读文本。
- 增加 CLI `research` 命令，可通过公司名和官网生成客户情报。
- 增加 Provider 单元测试，核心测试从 3 个增加到 5 个。
- 增加 `LocalDraftCRMProvider`，把跟进话术保存为本地待审核 CRM 草稿。
- 增加 CLI `draft-follow-up` 命令。
- 核心测试从 5 个增加到 6 个。
- 重构 `FollowUpAgent`，加入参考 SalesGPT 的销售阶段 Playbook。
- 不同销售阶段现在会输出不同目标、关注重点、下一步动作和风险提醒。
- 核心测试从 6 个增加到 7 个。
- 增加 `OpenAIResponsesLLMProvider`，通过 Responses API 生成结构化 JSON。
- 增加 `llm_tasks.py`，把 LLM 任务层和 Agent 主逻辑隔离。
- `draft-follow-up` 支持 `--use-llm`。
- 核心测试从 7 个增加到 8 个。
- 增加标准库 Web UI：客户情报、跟进话术、销售复盘、本地 CRM 草稿保存。
- 增加 `run_web.ps1`，不依赖 FastAPI 即可启动 UI。
- 核心测试从 8 个增加到 9 个。
- 按高质量 CRM / Agent 工作台方向重构标准库 Web UI：左侧导航、顶部状态、任务表单、结果面板和响应式移动端布局。
- `run_web.ps1` 支持通过 `INDUSTRIAL_SALES_AGENT_PORT` 指定端口。
- 使用 Edge Headless 做桌面和移动端截图检查，确认无明显遮挡和横向溢出。
- 安装本地 Python 3.12 + Crawl4AI 实验环境，使用系统 Edge 跑通网页转 Markdown demo。
- 增加 `Crawl4AIResearchProvider`，通过外部 runner 接入 Crawl4AI，不强制主项目安装重型依赖。
