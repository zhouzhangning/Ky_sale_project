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
