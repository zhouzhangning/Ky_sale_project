from industrial_sales_agent.models import CustomerProfile
from industrial_sales_agent.providers import Crawl4AIResearchProvider, LocalDraftCRMProvider, WebsiteResearchProvider


class StubWebsiteResearchProvider(WebsiteResearchProvider):
    def _fetch(self, url: str) -> str:
        return """
        <html>
          <head><title>测试食品公司</title><style>.x{}</style></head>
          <body>
            <h1>坚果加工与分选</h1>
            <p>我们提供坚果、冻干水果和休闲食品加工。</p>
            <script>ignored()</script>
            <p>公司关注异物控制、产能提升和质量稳定。</p>
          </body>
        </html>
        """


class StubCrawl4AIResearchProvider(Crawl4AIResearchProvider):
    def _crawl(self, url: str) -> dict:
        return {
            "success": True,
            "url": url,
            "markdown": "# 测试客户官网\n\n主营坚果加工，关注异物控制。",
            "error": "",
        }


class FailingCrawl4AIResearchProvider(Crawl4AIResearchProvider):
    def _crawl(self, url: str) -> dict:
        raise RuntimeError("runner failed")


def test_website_provider_extracts_readable_markdown() -> None:
    customer = CustomerProfile(company_name="测试食品公司", website="https://example.com", industry="食品加工")
    docs = StubWebsiteResearchProvider().research_customer(customer)
    assert len(docs) == 2
    website_doc = docs[1]
    assert website_doc.title == "测试食品公司"
    assert "坚果加工与分选" in website_doc.markdown
    assert "ignored" not in website_doc.markdown


def test_crawl4ai_provider_uses_runner_markdown() -> None:
    customer = CustomerProfile(company_name="测试食品公司", website="https://example.com", industry="食品加工")
    docs = StubCrawl4AIResearchProvider().research_customer(customer)
    assert len(docs) == 2
    assert docs[1].title == "测试客户官网"
    assert "异物控制" in docs[1].markdown


def test_crawl4ai_provider_keeps_manual_context_on_failure() -> None:
    customer = CustomerProfile(company_name="测试食品公司", website="https://example.com", industry="食品加工")
    docs = FailingCrawl4AIResearchProvider().research_customer(customer)
    assert len(docs) == 2
    assert docs[0].source == "manual"
    assert docs[1].title == "crawl4ai_fetch_failed"
    assert "runner failed" in docs[1].markdown


def test_local_draft_crm_provider_writes_and_reads(tmp_path) -> None:
    path = tmp_path / "drafts.jsonl"
    provider = LocalDraftCRMProvider(storage_path=path)
    draft = provider.create_follow_up_draft("测试客户", {"message": "待审核话术"})
    assert draft["status"] == "draft_only"
    assert path.exists()

    context = provider.get_customer_context("测试客户")
    assert context["source"] == "local_draft"
    assert len(context["drafts"]) == 1
    assert context["drafts"][0]["payload"]["message"] == "待审核话术"
