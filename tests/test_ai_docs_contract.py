import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUSINESS = ROOT / "docs/Wildbound_Business_Plan_V1.8_AI_CN.md"
PRODUCT = ROOT / "docs/Wildbound_Product_Design_V1.2_AI_CN.md"
SPEC_DIR = ROOT / "specs/002-wildbound-ai-companion"


def test_ai_revision_keeps_baseline_and_stage_boundaries():
    business = BUSINESS.read_text()
    product = PRODUCT.read_text()
    assert "Business_Plan_V1.7_CN.pdf" in business
    assert "Product_Design_V1.1_CN.pdf" in product
    for stage in ("A：", "B0：", "B1：", "B2：", "C："):
        assert stage in product
    assert "3D/真机/100 DNA" in business
    assert "不因本稿自动增加开发范围" in product


def test_ai_revision_preserves_truth_consent_and_game_authority():
    product = PRODUCT.read_text()
    for source in ("verified_activity", "user_report", "fictional_event"):
        assert source in product
    for term in ("删除", "授权", "幂等", "静默", "模型不能写 DNA"):
        assert term in product
    assert "不出售出生 DNA" in BUSINESS.read_text()


def test_ai_spec_kit_has_separate_client_server_work_and_gates():
    spec = (SPEC_DIR / "spec.md").read_text()
    plan = (SPEC_DIR / "plan.md").read_text()
    tasks = (SPEC_DIR / "tasks.md").read_text()
    for stage in ("B0", "B1", "B2", "C"):
        assert stage in spec and stage in plan and stage in tasks
    for label in ("### 客户端", "### 服务端"):
        assert tasks.count(label) >= 3
    for boundary in ("删除", "幂等", "静默", "模型"):
        assert boundary in spec and boundary in plan and boundary in tasks
    assert "001" in tasks and "不计入本阶段完成状态" in (
        ROOT / "specs/001-wildbound-life-lab/tasks.md"
    ).read_text()


def test_ai_plan_reuses_existing_ios_demo_without_claiming_asset_gate_passed():
    baseline = (SPEC_DIR / "demo-baseline-2026-11-30.md").read_text()
    plan = (SPEC_DIR / "plan.md").read_text()
    tasks = (SPEC_DIR / "tasks.md").read_text()
    assert "apps/ios/WildboundApp" in baseline
    assert "RealityPetView" in baseline and "ForestSpirit.usdz" in baseline
    assert "真机触觉/帧率与 100 个 DNA 个体也未完成" in baseline
    assert "B0 用户验证的前置闸门" in plan
    assert "- [x] T002" in tasks
    assert "真机基线仍待" in tasks


def test_b0_contract_example_is_parseable_and_preserves_sources():
    contract = (SPEC_DIR / "contracts.md").read_text()
    example = re.search(r"```json\n(.*?)\n```", contract, re.DOTALL)
    assert example is not None
    payload = json.loads(example.group(1))
    assert payload["schema_version"] == 1
    assert payload["identity"]["identity_origin"] == "demo"
    assert payload["identity"]["genome_version"] is None
    assert payload["persona"]["pet_id"] == payload["identity"]["pet_id"]
    assert payload["persona"]["tone_preference"] == "quiet"
    assert payload["persona"]["initiative_preference"] == "quiet"
    assert payload["persona"]["persona_version"] == 1
    assert payload["activity_events"][0]["source_type"] == "user_report"
    assert "fictional_event" in contract
    assert "linked_to_event_id" in contract
    assert "日记与后续实验指标按首条计一次" in contract


def test_b0_healthkit_decision_keeps_cloud_and_other_permissions_out():
    research = (SPEC_DIR / "research.md").read_text()
    assert "B0 不请求定位、麦克风、通知或云端记忆权限" in research
    assert "不上传 HealthKit 原始数据" in research
    assert "无法通过授权结果判断" in research


def test_b0_voice_choice_is_click_to_play_and_separate_from_voice_poc():
    business = BUSINESS.read_text()
    product = PRODUCT.read_text()
    tasks = (SPEC_DIR / "tasks.md").read_text()
    assert "用户点击后播放简短台词" in business
    assert "点击后播放简短台词" in product
    assert "真机听感和中断验收仍待完成" in business
    assert "B0 点击式系统语音不代表本任务完成" in tasks


def test_experiment_plan_does_not_count_imports_as_accompanied_activities():
    measurement = (SPEC_DIR / "measurement-plan.md").read_text()
    tasks = (SPEC_DIR / "tasks.md").read_text()
    for required in (
        "B0 cohort", "B1/B2 实验 cohort", "D1/D7/D30", "distinctActivities",
        "历史导入", "打断投诉", "记忆纠错", "单用户成本", "意向治疗",
        "立即暂停暴露", "招募前登记表", "不可改写登记版本",
    ):
        assert required in measurement
    assert "不能把历史导入或第二条普通活动记录冒充二次携宠" in tasks
    assert "历史导入即使在分配后发生也不算新活动" in measurement
    assert "随行埋点未通过验收则**不得启动主指标实验**" in measurement


def test_accompanied_outing_contract_keeps_user_intent_separate_from_verified_activity():
    contract = (SPEC_DIR / "contracts.md").read_text()
    measurement = (SPEC_DIR / "measurement-plan.md").read_text()
    assert "accompanied_session_id" in contract and "active_outing" in contract
    assert "取消不生成活动或成长" in contract
    assert "不能证明设备始终跟随或用户确实在户外" in contract
    assert "distinctAccompaniedActivities" in measurement
    assert "历史导入即使在分配后发生也不算新活动" in measurement
