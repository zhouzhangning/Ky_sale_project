from industrial_sales_agent.web import base_page


def test_base_page_contains_core_workspaces() -> None:
    page = base_page()
    assert "客户情报" in page
    assert "跟进话术" in page
    assert "销售复盘" in page
    assert "/intelligence" in page
    assert "/follow-up" in page
    assert "/debrief" in page
