from __future__ import annotations

import re
import json
import os
import subprocess
import uuid
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Protocol

from .models import CustomerProfile


@dataclass
class ResearchDocument:
    source: str
    title: str
    markdown: str


class ResearchProvider(Protocol):
    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        """Return LLM-friendly customer research documents."""


class CRMProvider(Protocol):
    def get_customer_context(self, company_name: str) -> dict:
        """Read CRM context. Implementations may call Twenty or another CRM."""

    def create_follow_up_draft(self, company_name: str, payload: dict) -> dict:
        """Create a draft record. Implementations must not send external messages."""


class LLMProvider(Protocol):
    def generate_json(self, system_prompt: str, user_payload: dict, schema: dict | None = None) -> dict:
        """Generate structured JSON output."""


class _ReadableHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "svg"}:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in {"p", "div", "section", "article", "li", "h1", "h2", "h3", "br"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in {"p", "li", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        text = re.sub(r"\s+", " ", data).strip()
        if not text or self._skip_depth:
            return
        if self._in_title:
            self.title += text
        self.parts.append(text)

    def markdown(self, limit: int = 8000) -> str:
        raw = "\n".join(part for part in self.parts if part.strip())
        lines = [line.strip() for line in raw.splitlines() if line.strip()]
        deduped: list[str] = []
        seen = set()
        for line in lines:
            if line in seen:
                continue
            seen.add(line)
            deduped.append(line)
        return "\n".join(deduped)[:limit]


class ManualResearchProvider:
    """MVP provider: convert user-provided customer notes into a research document."""

    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        notes = customer.notes or "暂无额外备注。"
        products = "、".join(customer.products) if customer.products else "未知"
        markdown = (
            f"# {customer.company_name}\n\n"
            f"- 行业：{customer.industry or '未知'}\n"
            f"- 地区：{customer.location or '未知'}\n"
            f"- 产品：{products}\n"
            f"- 目标物料：{customer.target_material or '未知'}\n"
            f"- 现有流程：{customer.current_process or '未知'}\n"
            f"- 备注：{notes}\n"
        )
        return [ResearchDocument(source="manual", title=customer.company_name, markdown=markdown)]


class WebsiteResearchProvider:
    """Lightweight website research provider inspired by Crawl4AI/Firecrawl.

    This is a no-dependency MVP adapter. Later versions can replace it with
    Crawl4AIResearchProvider or FirecrawlResearchProvider while keeping the
    same ResearchProvider interface.
    """

    def __init__(self, timeout_seconds: int = 12) -> None:
        self.timeout_seconds = timeout_seconds

    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        docs = ManualResearchProvider().research_customer(customer)
        if not customer.website:
            return docs

        try:
            html = self._fetch(str(customer.website))
            parser = _ReadableHTMLParser()
            parser.feed(html)
            title = parser.title or customer.company_name
            markdown = parser.markdown()
            if markdown:
                docs.append(
                    ResearchDocument(
                        source=str(customer.website),
                        title=title,
                        markdown=f"# {title}\n\n{markdown}",
                    )
                )
        except Exception as exc:
            docs.append(
                ResearchDocument(
                    source=str(customer.website),
                    title="website_fetch_failed",
                    markdown=f"官网抓取失败：{exc}",
                )
            )
        return docs

    def _fetch(self, url: str) -> str:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 industrial-sales-agent/0.1",
                "Accept": "text/html,application/xhtml+xml,text/plain,*/*",
            },
        )
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            raw = response.read(2_000_000)
            encoding = response.headers.get_content_charset() or "utf-8"
            return raw.decode(encoding, errors="ignore")


class Crawl4AIResearchProvider:
    """Research provider backed by an external Crawl4AI runner.

    Crawl4AI is intentionally kept out of the main app dependency set. The
    provider calls a configured Python runner and keeps the same
    ResearchProvider contract as the lightweight WebsiteResearchProvider.
    """

    def __init__(
        self,
        python_executable: str | None = None,
        runner_script: str | None = None,
        timeout_seconds: int = 60,
    ) -> None:
        self.python_executable = python_executable or os.environ.get(
            "CRAWL4AI_PYTHON",
            r"D:\test\crawler-lab\.venv\Scripts\python.exe",
        )
        self.runner_script = runner_script or os.environ.get(
            "CRAWL4AI_RUNNER",
            r"D:\test\crawler-lab\crawl4ai_fetch.py",
        )
        self.timeout_seconds = timeout_seconds

    def research_customer(self, customer: CustomerProfile) -> list[ResearchDocument]:
        docs = ManualResearchProvider().research_customer(customer)
        if not customer.website:
            return docs

        try:
            payload = self._crawl(str(customer.website))
            markdown = str(payload.get("markdown") or "").strip()
            if not payload.get("success"):
                raise RuntimeError(payload.get("error") or "Crawl4AI returned success=false")
            if markdown:
                docs.append(
                    ResearchDocument(
                        source=str(payload.get("url") or customer.website),
                        title=self._title_from_markdown(markdown, customer.company_name),
                        markdown=markdown,
                    )
                )
        except Exception as exc:
            docs.append(
                ResearchDocument(
                    source=str(customer.website),
                    title="crawl4ai_fetch_failed",
                    markdown=f"Crawl4AI 抓取失败：{exc}",
                )
            )
        return docs

    def _crawl(self, url: str) -> dict:
        command = [self.python_executable, self.runner_script, url]
        env = os.environ.copy()
        env.setdefault("CRAWL4_AI_BASE_DIRECTORY", str(Path(self.runner_script).resolve().parent))
        completed = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=self.timeout_seconds,
            env=env,
        )
        first_line = next((line for line in completed.stdout.splitlines() if line.strip()), "")
        if not first_line:
            raise RuntimeError("Crawl4AI runner returned empty output")
        return json.loads(first_line)

    def _title_from_markdown(self, markdown: str, fallback: str) -> str:
        for line in markdown.splitlines():
            text = line.strip()
            if text.startswith("#"):
                return text.lstrip("#").strip() or fallback
        return fallback


class MockCRMProvider:
    """MVP CRM provider. Real Twenty integration should implement the same interface."""

    def get_customer_context(self, company_name: str) -> dict:
        return {"company_name": company_name, "source": "mock", "records": []}

    def create_follow_up_draft(self, company_name: str, payload: dict) -> dict:
        return {"company_name": company_name, "draft": payload, "status": "draft_only"}


class LocalDraftCRMProvider:
    """Persist CRM drafts locally for human review.

    This provider intentionally does not send messages or write external CRM
    records. It creates a JSONL audit trail that can later be reviewed and
    copied into Twenty or another CRM.
    """

    def __init__(self, storage_path: Path | None = None) -> None:
        root = Path(__file__).resolve().parents[1]
        self.storage_path = storage_path or root / "data" / "runtime" / "crm_drafts.jsonl"

    def get_customer_context(self, company_name: str) -> dict:
        drafts = []
        if self.storage_path.exists():
            for line in self.storage_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                item = json.loads(line)
                if item.get("company_name") == company_name:
                    drafts.append(item)
        return {"company_name": company_name, "source": "local_draft", "drafts": drafts}

    def create_follow_up_draft(self, company_name: str, payload: dict) -> dict:
        record = {
            "id": str(uuid.uuid4()),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "company_name": company_name,
            "status": "draft_only",
            "payload": payload,
        }
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with self.storage_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record


class OpenAIResponsesLLMProvider:
    """Structured JSON provider using the OpenAI Responses API.

    Uses only Python standard library so the project can run before SDK
    dependencies are installed. The provider is side-effect free: it only
    returns structured text and never calls external customer systems.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 60,
    ) -> None:
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
        self.timeout_seconds = timeout_seconds
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is not configured")

    def generate_json(self, system_prompt: str, user_payload: dict, schema: dict | None = None) -> dict:
        text_format = (
            {
                "type": "json_schema",
                "name": "industrial_sales_agent_result",
                "strict": True,
                "schema": schema,
            }
            if schema
            else {"type": "json_object"}
        )
        payload = {
            "model": self.model,
            "input": [
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": system_prompt}],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": "请只返回 JSON。\n\n" + json.dumps(user_payload, ensure_ascii=False),
                        }
                    ],
                },
            ],
            "text": {"format": text_format},
        }
        request = urllib.request.Request(
            "https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            response_payload = json.loads(response.read().decode("utf-8"))
        return self._extract_json(response_payload)

    def _extract_json(self, response_payload: dict) -> dict:
        chunks: list[str] = []
        for item in response_payload.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    chunks.append(content.get("text", ""))
        if not chunks:
            raise RuntimeError("OpenAI response did not include output_text")
        text = "\n".join(chunks).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, flags=re.S)
            if not match:
                raise
            return json.loads(match.group(0))
