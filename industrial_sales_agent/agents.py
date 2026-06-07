from __future__ import annotations

from .models import (
    CRMFields,
    CustomerIntelligenceRequest,
    CustomerIntelligenceResult,
    DebriefRequest,
    DebriefResult,
    FollowUpRequest,
    FollowUpResult,
    SalesStage,
)
from .providers import ManualResearchProvider, ResearchProvider


INDUSTRIAL_DISCOVERY_QUESTIONS = [
    "当前产线主要处理什么物料，粒径、颜色、湿度、杂质类型分别是什么？",
    "现在人工挑选或现有设备的产能、误剔、漏检、维护痛点是什么？",
    "客户最关注检测率、误剔率、产能、稳定性、换产便利性中的哪几项？",
    "是否有代表性样品、缺陷样品、良品样品可以做测试？",
    "最终验收按什么指标判断：检测率、纯度、带出比、产能还是投诉下降？",
    "决策链里谁负责技术、生产、采购、财务和最终拍板？",
]


class CustomerIntelligenceAgent:
    def __init__(self, research_provider: ResearchProvider | None = None) -> None:
        self.research_provider = research_provider or ManualResearchProvider()

    def run(self, request: CustomerIntelligenceRequest) -> CustomerIntelligenceResult:
        customer = request.customer
        research_docs = self.research_provider.research_customer(customer)
        industry = customer.industry or "未知行业"
        material = customer.target_material or "客户核心物料"
        products = "、".join(customer.products) if customer.products else "客户主营产品"

        snapshot = [
            f"客户：{customer.company_name}",
            f"行业：{industry}",
            f"产品/业务：{products}",
            f"目标物料：{material}",
        ]
        if customer.website:
            snapshot.append(f"官网：{customer.website}")
        if customer.current_process:
            snapshot.append(f"现有流程：{customer.current_process}")
        if customer.notes:
            snapshot.append(f"备注：{customer.notes}")
        for doc in research_docs:
            snapshot.append(f"情报来源：{doc.source} / {doc.title}")

        likely_pains = [
            f"{material} 的人工检测或分选一致性不足，可能影响质量稳定。",
            "产线速度、人员成本、返工成本或客户投诉可能是核心业务痛点。",
            "如果已有竞品设备，客户可能关注误剔率、维护响应和复杂物料适应性。",
            "如果客户仍依赖人工，ROI 可以从节省人工、降低投诉、提升产能切入。",
        ]

        technical_validation = [
            "收集良品、缺陷品、边界样品，确认样品代表性。",
            "定义检测率、误剔率、产能、稳定性和换产时间等验收指标。",
            "确认现场上料、摊铺、光源、相机、剔除机构和空间限制。",
            "如果涉及颜色接近或内部成分差异，评估是否需要 NIR/SWIR/高光谱方案。",
        ]

        value_angles = [
            "把技术能力转成客户业务结果：减少人工、降低漏检、降低投诉、提升产能。",
            "用样品测试数据支撑方案，而不是提前承诺固定检测率。",
            "把售后响应、调试经验、物料适配能力作为竞品比较重点。",
        ]

        risks = [
            "未拿到代表性样品前，不承诺最终检测效果。",
            "客户现场给料状态和测试样品不一致，会影响落地效果。",
            "如果客户只比较设备价格，需要补充 TCO、良率和投诉成本对比。",
        ]

        next_actions = [
            "向客户索要样品图片、缺陷定义、当前产线视频和基础产能数据。",
            "约定一次技术需求访谈，确认验收指标和决策链。",
            "准备样品测试计划或初步方案框架。",
        ]

        return CustomerIntelligenceResult(
            customer_snapshot=snapshot,
            likely_pains=likely_pains,
            discovery_questions=INDUSTRIAL_DISCOVERY_QUESTIONS,
            technical_validation=technical_validation,
            value_angles=value_angles,
            risks=risks,
            next_actions=next_actions,
        )


class FollowUpAgent:
    def run(self, request: FollowUpRequest) -> FollowUpResult:
        customer = request.customer
        stage_label = self._stage_label(request.stage)
        material = customer.target_material or "贵司物料"
        next_step = request.desired_next_step

        wechat = (
            f"{customer.company_name}您好，结合上次沟通的{material}分选/检测需求，"
            f"我这边建议下一步先把样品和验收指标确认清楚。"
            f"这样我们给出的方案会更贴近现场，不会只停留在设备参数上。"
            f"方便的话，我们可以约个时间把物料、缺陷、产能和验收方式过一遍。"
        )

        email_subject = f"{customer.company_name} {material}检测/分选需求下一步建议"
        email_body = (
            f"您好，\n\n"
            f"基于目前处于“{stage_label}”阶段，我建议下一步围绕三个问题推进：\n"
            f"1. 明确{material}的良品、缺陷品和边界样品；\n"
            f"2. 明确验收指标，例如检测率、误剔率、产能、稳定性；\n"
            f"3. 确认现场给料、安装空间、已有设备和决策流程。\n\n"
            f"如果这些信息确认完整，我们可以更快判断技术路线，并给出样品测试或初步方案。\n\n"
            f"下一步建议：{next_step}。\n"
        )

        call_opening = (
            f"您好，我想占用几分钟确认一下上次提到的{material}问题。"
            f"我重点不是推设备型号，而是先确认现场痛点和验收标准，避免后面方案偏掉。"
        )

        objection_response = None
        if request.objection:
            objection_response = (
                f"关于您提到的“{request.objection}”，我建议先不要只按口头判断。"
                f"我们可以用代表性样品和明确指标做验证，再比较方案成本、稳定性和售后风险。"
            )

        return FollowUpResult(
            wechat_message=wechat,
            email_subject=email_subject,
            email_body=email_body,
            call_opening=call_opening,
            objection_response=objection_response,
            next_step=next_step,
        )

    def _stage_label(self, stage: SalesStage) -> str:
        labels = {
            SalesStage.prospecting: "线索开发",
            SalesStage.first_contact: "首次触达",
            SalesStage.discovery: "需求诊断",
            SalesStage.sample_test: "样品测试",
            SalesStage.proposal: "方案报价",
            SalesStage.negotiation: "商务谈判",
            SalesStage.stalled: "停滞跟进",
            SalesStage.won: "已成交",
            SalesStage.lost: "已丢单",
        }
        return labels.get(stage, stage.value)


class DebriefAgent:
    def run(self, request: DebriefRequest) -> DebriefResult:
        notes = request.meeting_notes
        customer = request.customer

        crm_fields = CRMFields(
            need=self._extract_or_default(notes, ["需求", "痛点", "问题"], "需人工补充：客户核心需求尚未明确。"),
            budget=self._extract_or_default(notes, ["预算", "价格", "报价"], "需确认预算范围和价格敏感点。"),
            decision_chain=self._extract_or_default(notes, ["老板", "采购", "技术", "生产", "决策"], "需确认技术、生产、采购、财务和最终决策人。"),
            technical_focus=self._extract_or_default(notes, ["检测", "误剔", "漏检", "产能", "稳定"], "需确认检测率、误剔率、产能和稳定性指标。"),
            competitor=self._extract_or_default(notes, ["竞品", "厂家", "已有设备"], "暂未发现明确竞品信息。"),
            timeline=self._extract_or_default(notes, ["时间", "周期", "交期", "上线"], "需确认项目时间表。"),
            next_action="索要代表性样品和现场产线信息，约定技术需求确认会。",
        )

        risks = []
        if "样品" not in notes:
            risks.append("未提到样品，技术可行性和效果承诺风险较高。")
        if "验收" not in notes and "指标" not in notes:
            risks.append("未定义验收指标，后续容易出现效果争议。")
        if "预算" not in notes and "价格" not in notes:
            risks.append("未确认预算或价格敏感度，报价策略不足。")
        if not risks:
            risks.append("暂无明显高风险点，但仍需用样品测试验证效果。")

        missing = [
            "代表性样品和缺陷样品",
            "当前产能、人工数和投诉/返工成本",
            "检测率、误剔率、产能、稳定性等验收指标",
            "决策链和预算范围",
        ]

        next_actions = [
            "整理客户需求摘要并发给客户确认。",
            "准备样品测试计划。",
            "确认现场安装条件和验收标准。",
            "约定下一次技术沟通时间。",
        ]

        summary = (
            f"{customer.company_name} 当前处于 {request.stage.value} 阶段。"
            f"本次沟通需要重点补齐样品、验收指标、预算和决策链。"
            f"建议下一步以样品测试计划推动，而不是直接进入报价。"
        )

        return DebriefResult(
            crm_fields=crm_fields,
            summary_for_manager=summary,
            risks=risks,
            next_actions=next_actions,
            missing_information=missing,
        )

    def _extract_or_default(self, notes: str, keywords: list[str], default: str) -> str:
        sentences = [part.strip() for part in notes.replace("\n", "。").split("。") if part.strip()]
        hits = [sentence for sentence in sentences if any(keyword in sentence for keyword in keywords)]
        return "；".join(hits[:2]) if hits else default
