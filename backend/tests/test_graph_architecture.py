from __future__ import annotations

from app.ml.graph_planner import (
    ComplexityEstimator,
    ComputationalGraphPlanner,
    estimate_execution_confidence,
)
from app.ml.simulation import run_self_optimizing_graph_benchmark
from app.ml.tools import run_deterministic_external_tool, safe_evaluate_math


def test_safe_ast_math_and_tool_execution() -> None:
    assert safe_evaluate_math("(1250 * 0.04) + 180") == 230.0
    out = run_deterministic_external_tool("Compute ROI for spend=500 revenue=1350")
    assert out["success"] is True
    assert out["result"]["roi_pct"] == 170.0


def test_complexity_estimator_and_dynamic_graph_tiers() -> None:
    est = ComplexityEstimator()
    planner = ComputationalGraphPlanner()

    # 1. Easy request -> Small Model only
    easy_a = est.assess("Hello, what is HTTP 200?", context={"complexity_estimate": 0.15}, risk_level="low")
    easy_plan = planner.build_plan(easy_a)
    assert easy_a.tier == "easy"
    assert easy_plan.primary_model_tier == "small"
    assert [n.component_type for n in easy_plan.nodes] == ["complexity_estimator", "model", "confidence_check"]

    # 2. Moderate RAG + Tool request -> RAG + Tool + Medium Model
    mod_a = est.assess(
        "According to policy guidelines, calculate (100 * 0.5) + 25 for budget pacing.",
        context={"complexity_estimate": 0.52},
    )
    mod_plan = planner.build_plan(mod_a)
    mod_types = {n.component_type for n in mod_plan.nodes}
    assert mod_a.tier == "moderate"
    assert mod_plan.primary_model_tier == "medium"
    assert {"rag_retriever", "external_tool", "model"} <= mod_types

    # 3. High-risk Multimodal request -> Vision + RAG + Tool + Reasoning + Verifier
    high_a = est.assess(
        "According to policy guidelines, audit financial chart anomaly and prove safety for spend=100 revenue=300.",
        modalities=["vision"],
        risk_level="high",
    )
    high_plan = planner.build_plan(high_a)
    high_types = {n.component_type for n in high_plan.nodes}
    assert high_a.tier == "high_risk"
    assert high_plan.primary_model_tier == "reasoning"
    assert {"vision_audio", "rag_retriever", "external_tool", "model", "verifier"} <= high_types


def test_confidence_estimator_triggers_escalation_on_mismatch() -> None:
    est = ComplexityEstimator()
    ass = est.assess("Prove contextual bandit regret bound under budget constraints.", context={"complexity_estimate": 0.85})
    conf, reasons = estimate_execution_confidence(
        assessment=ass,
        model_tier="small",
        quality_score=0.78,
        rag_docs_count=0,
        tool_result=None,
        verifier_passed=None,
    )
    assert conf < 0.72
    assert len(reasons) >= 2


def test_live_graph_routing_escalation_and_benchmark_endpoint(test_client) -> None:
    signup = test_client.post(
        "/api/v1/auth/signup",
        json={"email": "graph@example.com", "name": "Graph Tester", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}
    exp = test_client.post(
        "/api/v1/experiments",
        json={
            "name": "Self-Optimizing Graph Exp",
            "domain": "ai_inference",
            "mode": "live_online",
            "algorithm": "contextual_thompson_sampling",
            "total_budget": 20.0,
            "daily_budget": 10.0,
        },
        headers=headers,
    ).json()

    # Easy request -> early termination without escalation
    easy = test_client.post(
        "/api/v1/inference",
        json={
            "experiment_id": exp["id"],
            "prompt": "Define CTR briefly.",
            "context": {"complexity_estimate": 0.15, "requires_retrieval": False},
            "risk_level": "low",
            "confidence_threshold": 0.70,
        },
        headers=headers,
    )
    assert easy.status_code == 200
    g_easy = easy.json()["graph_execution"]
    assert g_easy["assessment"]["tier"] == "easy"
    assert g_easy["escalations_count"] == 0
    assert g_easy["termination_reason"] == "early_termination_confident"

    # High-threshold request forcing automatic escalation
    esc = test_client.post(
        "/api/v1/inference",
        json={
            "experiment_id": exp["id"],
            "prompt": "According to policy guidelines, calculate (400 * 0.25) + 50 and verify compliance.",
            "context": {"complexity_estimate": 0.48},
            "modalities": ["vision"],
            "confidence_threshold": 0.96,
            "max_escalations": 2,
        },
        headers=headers,
    )
    assert esc.status_code == 200
    g_esc = esc.json()["graph_execution"]
    assert g_esc["escalations_count"] >= 1
    assert len(g_esc["execution_trace"]) >= 5

    # Benchmark endpoint comparison vs fixed pipelines
    bench_resp = test_client.get("/api/v1/static/graph-benchmark?rounds=150", headers=headers)
    assert bench_resp.status_code == 200
    bench = bench_resp.json()
    assert bench["reward_lift_over_best_fixed_pct"] > 0.0
    assert len(bench["pipelines"]) == 4

    # Direct simulation check
    direct_bench = run_self_optimizing_graph_benchmark(rounds=200, budget_limit=2.5, seed=42)
    assert direct_bench["reward_lift_over_best_fixed_pct"] > 0.0

    # Persisted computational graph traces + Live CTR optimization sweep in analytics
    sweep_resp = test_client.post(f"/api/v1/experiments/{exp['id']}/automation/ctr-sweep", headers=headers)
    assert sweep_resp.status_code == 200
    sweep = sweep_resp.json()
    assert sweep["winning_route_key"]
    assert len(sweep["route_ctr_breakdown"]) == 4

    analytics_resp = test_client.get(f"/api/v1/experiments/{exp['id']}/analytics", headers=headers)
    assert analytics_resp.status_code == 200
    ana = analytics_resp.json()
    assert ana["summary"]["graph_traces_count"] >= 2
    assert ana["summary"]["graph_escalations_count"] >= 1
    assert len(ana["graph_traces"]) >= 2
    assert len(ana["ctr_automation_events"]) >= 1


def test_ad_showcase_multi_image_upload_and_live_ctr_optimization(test_client) -> None:
    import json
    from io import BytesIO
    from PIL import Image

    signup = test_client.post(
        "/api/v1/auth/signup",
        json={"email": "adshowcase@example.com", "name": "Ad Showcase Tester", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

    # Build 5 real in-memory PNG banner images
    files = []
    meta = []
    for idx in range(5):
        buf = BytesIO()
        Image.new("RGB", (320, 180), (20 + idx * 35, 100, 180)).save(buf, format="PNG")
        buf.seek(0)
        files.append(("files", (f"banner_{idx + 1}.png", buf.read(), "image/png")))
        meta.append({"headline": f"Offer Banner #{idx + 1}", "cta": "Shop Now", "cpc_usd": 0.015})

    upload_resp = test_client.post(
        "/api/v1/ad-showcase/upload",
        data={
            "campaign_name": "5-Image Custom Banner Showcase",
            "algorithm": "thompson_sampling",
            "total_budget": "500",
            "metadata_json": json.dumps(meta),
        },
        files=files,
        headers=headers,
    )
    assert upload_resp.status_code == 201
    up = upload_resp.json()
    assert up["uploaded_count"] == 5
    exp_id = up["experiment"]["id"]
    first_img_url = up["creatives"][0]["configuration"]["image_url"]
    assert first_img_url.startswith("/uploads/creatives/")

    # Serve 1 ad impression with deferred manual click feedback
    serve_resp = test_client.post(
        "/api/v1/inference",
        json={
            "experiment_id": exp_id,
            "prompt": "Serve ad on GrowKaro showcase feed",
            "context": {"domain": "ecommerce", "complexity_estimate": 0.75},
            "auto_feedback": False,
            "enable_dynamic_graph": False,
        },
        headers=headers,
    )
    assert serve_resp.status_code == 200
    served = serve_resp.json()
    assert served["selected_route"]["configuration"]["image_url"].startswith("/uploads/creatives/")

    # Before clicking, live_ctr_pct should accurately reflect 0 clicks / 1 view = 0.0%
    pre_ana = test_client.get(f"/api/v1/experiments/{exp_id}/analytics", headers=headers).json()
    served_stats_pre = next(r for r in pre_ana["routes"] if r["route_id"] == served["selected_route"]["id"])
    assert served_stats_pre["requests"] == 1
    assert served_stats_pre["clicks"] == 0
    assert served_stats_pre["live_ctr_pct"] == 0.0

    # Visitor clicks the ad -> 1 click / 1 view = 100.0% CTR
    fb_resp = test_client.post(
        f"/api/v1/inference/{served['request_id']}/feedback",
        json={"clicked": True, "converted": True, "event_type": "ad_click", "quality_score": 0.96},
        headers=headers,
    )
    assert fb_resp.status_code == 200

    post_ana = test_client.get(f"/api/v1/experiments/{exp_id}/analytics", headers=headers).json()
    served_stats_post = next(r for r in post_ana["routes"] if r["route_id"] == served["selected_route"]["id"])
    assert served_stats_post["clicks"] == 1
    assert served_stats_post["live_ctr_pct"] == 100.0

    # Verify sample creatives endpoint produces 6 ready-made banners cleanly
    sample_resp = test_client.post("/api/v1/ad-showcase/sample-creatives?count=6", headers=headers)
    assert sample_resp.status_code == 201
    sample_data = sample_resp.json()
    assert sample_data["uploaded_count"] == 6
    static_img = test_client.get(sample_data["creatives"][0]["configuration"]["image_url"])
    assert static_img.status_code == 200
    assert static_img.headers["content-type"].startswith("image/png")

    # Verify Initial A/B warmup -> RL handoff + live switch + TSV & DOCX exports
    s_exp_id = sample_data["experiment"]["id"]
    first_ab = test_client.post(
        "/api/v1/inference",
        json={"experiment_id": s_exp_id, "prompt": "Warmup 1", "auto_feedback": True, "enable_dynamic_graph": False},
        headers=headers,
    )
    assert first_ab.status_code == 200
    assert first_ab.json()["selection_reason"]["phase"] == "initial_ab_testing"

    # Run remaining warmup rounds so Phase 2 (RL) activates automatically
    warmup_n = sample_data["experiment"]["configuration"]["warmup_ab_rounds"]
    for i in range(2, warmup_n + 2):
        r = test_client.post(
            "/api/v1/inference",
            json={"experiment_id": s_exp_id, "prompt": f"Impression {i}", "auto_feedback": True, "enable_dynamic_graph": False},
            headers=headers,
        )
        assert r.status_code == 200
    assert r.json()["selection_reason"]["phase"] == "rl_live_optimization"

    # Live model switch (Thompson -> UCB1) + TSV & Word report downloads
    sw = test_client.patch(f"/api/v1/experiments/{s_exp_id}", json={"algorithm": "ucb"}, headers=headers)
    assert sw.status_code == 200
    assert sw.json()["algorithm"] == "ucb"

    tsv_resp = test_client.get(f"/api/v1/experiments/{s_exp_id}/report.tsv", headers=headers)
    assert tsv_resp.status_code == 200
    assert "CREATIVE_LEADERBOARD" in tsv_resp.text
    assert "IMPRESSION_LOG" in tsv_resp.text

    docx_resp = test_client.get(f"/api/v1/experiments/{s_exp_id}/report.docx", headers=headers)
    assert docx_resp.status_code == 200
    assert docx_resp.content[:2] == b"PK"

    # Server batch visitor simulation (avoids client rate limit during 100-visitor live demo)
    sim_resp = test_client.post(f"/api/v1/experiments/{s_exp_id}/simulate-visitors?count=30", headers=headers)
    assert sim_resp.status_code == 200
    sim_json = sim_resp.json()
    assert sim_json["simulated_visitors"] == 30
    assert sim_json["observations_count"] >= 45
