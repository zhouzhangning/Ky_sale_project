from industrial_sales_agent.models import CustomerProfile
from industrial_sales_agent.providers import LocalDraftCRMProvider, WebsiteResearchProvider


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


def test_website_provider_extracts_readable_markdown() -> None:
    customer = CustomerProfile(company_name="测试食品公司", website="https://example.com", industry="食品加工")
    docs = StubWebsiteResearchProvider().research_customer(customer)
    assert len(docs) == 2
    website_doc = docs[1]
    assert website_doc.title == "测试食品公司"
    assert "坚果加工与分选" in website_doc.markdown
    assert "ignored" not in website_doc.markdown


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
