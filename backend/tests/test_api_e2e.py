from __future__ import annotations


def _signup_and_headers(client, email: str, name: str, org_name: str) -> tuple[dict[str, str], dict]:
    resp = client.post(
        "/api/v1/auth/signup",
        json={"email": email, "name": name, "password": "StrongPassword123!", "organization_name": org_name},
    )
    assert resp.status_code == 200
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data


def test_health_and_readiness(test_client) -> None:
    assert test_client.get("/health").status_code == 200
    ready = test_client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "connected"


def test_org_isolation_live_routing_feedback_budget_and_static_flow(test_client) -> None:
    headers_a, data_a = _signup_and_headers(test_client, "orga@example.com", "Alice", "Org Alpha")
    headers_b, _data_b = _signup_and_headers(test_client, "orgb@example.com", "Bob", "Org Beta")

    me_a = test_client.get("/api/v1/me", headers=headers_a)
    assert me_a.status_code == 200
    assert me_a.json()["organization"]["id"] == data_a["organization_id"]

    # Create Live AI Inference Experiment in Org A with checkpoint interval = 3
    create_exp = test_client.post(
        "/api/v1/experiments",
        json={
            "name": "Org A Adaptive Router",
            "domain": "ai_inference",
            "mode": "live_online",
            "algorithm": "contextual_thompson_sampling",
            "total_budget": 10.0,
            "daily_budget": 5.0,
            "checkpoint_interval": 3,
        },
        headers=headers_a,
    )
    assert create_exp.status_code == 201
    exp_id = create_exp.json()["id"]
    assert create_exp.json()["routes_seeded"] == 4

    # Organization Isolation: Org B cannot access Org A experiment, budget, or routes
    assert test_client.get(f"/api/v1/experiments/{exp_id}", headers=headers_b).status_code == 404
    assert test_client.get(f"/api/v1/experiments/{exp_id}/budget", headers=headers_b).status_code == 404
    assert (
        test_client.post(
            "/api/v1/inference",
            json={"experiment_id": exp_id, "prompt": "Unauthorized probe"},
            headers=headers_b,
        ).status_code
        == 404
    )

    # Execute 4 live inference requests -> triggers optimization checkpoint at observation 3!
    req_ids = []
    for idx in range(4):
        inf = test_client.post(
            "/api/v1/inference",
            json={
                "experiment_id": exp_id,
                "prompt": f"Analyze contextual bandit regret bounds and budget safety #{idx}",
                "context": {"complexity_estimate": 0.75, "requires_retrieval": True, "domain": "analysis"},
                "auto_feedback": True,
            },
            headers=headers_a,
        )
        assert inf.status_code == 200
        body = inf.json()
        assert body["execution_mode"] == "deterministic_mock"
        assert body["telemetry"]["actual_cost"] > 0
        req_ids.append(body["request_id"])

    # Submit idempotent feedback twice -> second must deduplicate!
    fb_payload = {
        "event_type": "user_rating",
        "quality_score": 0.94,
        "source": "user_feedback",
        "idempotency_key": "idem-check-001",
    }
    fb1 = test_client.post(f"/api/v1/inference/{req_ids[0]}/feedback", json=fb_payload, headers=headers_a)
    assert fb1.status_code == 200
    assert fb1.json()["deduplicated"] is False

    fb2 = test_client.post(f"/api/v1/inference/{req_ids[0]}/feedback", json=fb_payload, headers=headers_a)
    assert fb2.status_code == 200
    assert fb2.json()["deduplicated"] is True

    # Check optimization checkpoint ran automatically
    opt_runs = test_client.get(f"/api/v1/experiments/{exp_id}/optimization-runs", headers=headers_a)
    assert opt_runs.status_code == 200
    assert len(opt_runs.json()) >= 1

    # Manual allocation override + rollback
    manual = test_client.post(
        f"/api/v1/experiments/{exp_id}/allocation/optimize",
        json={
            "manual_allocations": {
                "route-a-small": 40,
                "route-b-rag": 30,
                "route-c-reasoning": 20,
                "route-d-verified": 10,
            },
            "reason": "Manual test split",
        },
        headers=headers_a,
    )
    assert manual.status_code == 200
    assert manual.json()["new_allocation"]["route-a-small"] == 40.0

    rollback = test_client.post(
        f"/api/v1/experiments/{exp_id}/allocation/optimize",
        json={"rollback_version": 1, "reason": "Rollback to v1"},
        headers=headers_a,
    )
    assert rollback.status_code == 200
    assert rollback.json()["trigger_type"] == "rollback"

    # Budget exhaustion safe fallback test
    tight = test_client.post(
        "/api/v1/experiments",
        json={
            "name": "Tight Budget Test",
            "domain": "live_ads",
            "mode": "live_online",
            "algorithm": "thompson_sampling",
            "total_budget": 0.001,
            "daily_budget": 0.001,
        },
        headers=headers_a,
    )
    tight_id = tight.json()["id"]
    fallback_inf = test_client.post(
        "/api/v1/inference",
        json={"experiment_id": tight_id, "prompt": "Serve high-cost ad campaign"},
        headers=headers_a,
    )
    assert fallback_inf.status_code == 200
    assert fallback_inf.json()["request_status"] == "budget_fallback"
    assert fallback_inf.json()["telemetry"]["actual_cost"] == 0.0

    # Analytics & PDF Export
    analytics = test_client.get(f"/api/v1/experiments/{exp_id}/analytics", headers=headers_a)
    assert analytics.status_code == 200
    assert analytics.json()["summary"]["total_requests"] == 4

    pdf = test_client.get(f"/api/v1/experiments/{exp_id}/report.pdf", headers=headers_a)
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"

    # Static GrowKaro CSV Upload, Validation, Replay & Comparison
    bad_csv = test_client.post(
        "/api/v1/static/datasets/upload",
        files={"file": ("bad.csv", b"Ad 1,Ad 2\n1,2\n0,1\n", "text/csv")},
        headers=headers_a,
    )
    assert bad_csv.status_code == 422

    good_csv = test_client.post(
        "/api/v1/static/datasets/upload",
        files={"file": ("good.csv", b"Ad 1,Ad 2\n1,0\n1,0\n1,1\n0,0\n1,0\n", "text/csv")},
        headers=headers_a,
    )
    assert good_csv.status_code == 200
    ds_id = good_csv.json()["id"]

    static_run = test_client.post(
        "/api/v1/static/run",
        json={"dataset_id": ds_id, "algorithm": "thompson_sampling", "total_budget": 1000.0},
        headers=headers_a,
    )
    assert static_run.status_code == 200
    assert static_run.json()["execution_mode"] == "historical_replay"
    assert static_run.json()["is_live_execution"] is False

    # Admin overview & audit logs (Alice is org owner)
    overview = test_client.get("/api/v1/admin/overview", headers=headers_a)
    assert overview.status_code == 200
    assert overview.json()["online_requests"] >= 5

    audits = test_client.get("/api/v1/admin/audit-logs", headers=headers_a)
    assert audits.status_code == 200
    assert audits.json()["total"] >= 3


def test_experiment_isolation_policy_persistence_and_builtin_dataset(test_client) -> None:
    headers, _ = _signup_and_headers(test_client, "persist@example.com", "Dana", "Persist Org")
    e1 = test_client.post(
        "/api/v1/experiments",
        json={"name": "Exp One", "domain": "ai_inference", "mode": "live_online", "algorithm": "ucb"},
        headers=headers,
    ).json()["id"]
    e2 = test_client.post(
        "/api/v1/experiments",
        json={"name": "Exp Two", "domain": "ai_inference", "mode": "live_online", "algorithm": "ucb"},
        headers=headers,
    ).json()["id"]

    # Send traffic ONLY to Exp One
    for i in range(3):
        r = test_client.post(
            "/api/v1/inference",
            json={"experiment_id": e1, "prompt": f"Query {i}", "auto_feedback": True},
            headers=headers,
        )
        assert r.status_code == 200

    # Exp Two must remain untouched (0 requests, policy_version=1)
    a1 = test_client.get(f"/api/v1/experiments/{e1}/analytics", headers=headers).json()
    a2 = test_client.get(f"/api/v1/experiments/{e2}/analytics", headers=headers).json()
    assert a1["summary"]["total_requests"] == 3
    assert a1["experiment"]["policy_version"] > 1
    assert a2["summary"]["total_requests"] == 0
    assert a2["experiment"]["policy_version"] == 1

    # Simulate app restart over same DB and verify bandit_state & policy_version persist
    from app.main import create_app
    from fastapi.testclient import TestClient

    restarted_app = create_app()
    with TestClient(restarted_app) as restarted_client:
        a1_after = restarted_client.get(f"/api/v1/experiments/{e1}/analytics", headers=headers).json()
        assert a1_after["experiment"]["policy_version"] == a1["experiment"]["policy_version"]
        assert sum(r["bandit_observations"] for r in a1_after["routes"]) == 3

    # Built-in GrowKaro 10,000 x 10 dataset replay + benchmark suite
    builtin = test_client.post(
        "/api/v1/static/run",
        json={"use_builtin_dataset": True, "algorithm": "thompson_sampling", "total_budget": 1000.0},
        headers=headers,
    )
    assert builtin.status_code == 200
    assert builtin.json()["execution_mode"] == "historical_replay"
    assert sum(builtin.json()["result"]["selections"]) == 10000

    bench = test_client.get("/api/v1/static/benchmark-suite?rounds=100", headers=headers)
    assert bench.status_code == 200
    assert bench.json()["execution_mode"] == "synthetic_simulation"


def test_signup_payload_aliases_and_strict_starter_isolation(test_client) -> None:
    # Accept both "display_name" and "name" payloads seamlessly
    u1_resp = test_client.post(
        "/api/v1/auth/signup",
        json={
            "email": "creator1@example.com",
            "display_name": "Creator One",
            "password": "StrongPassword123!",
            "organization_name": "Creator One Brand",
        },
    )
    assert u1_resp.status_code == 200
    u1 = u1_resp.json()
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}

    u2_resp = test_client.post(
        "/api/v1/auth/signup",
        json={
            "email": "creator2@example.com",
            "name": "Creator Two",
            "password": "StrongPassword123!",
        },
    )
    assert u2_resp.status_code == 200
    u2 = u2_resp.json()
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}
    assert u1["organization_id"] != u2["organization_id"]

    # Both new users receive their own isolated 2 starter experiments cleanly
    exps1 = test_client.get("/api/v1/experiments", headers=h1).json()["items"]
    exps2 = test_client.get("/api/v1/experiments", headers=h2).json()["items"]
    assert len(exps1) == 2
    assert len(exps2) == 2
    ids1 = {e["id"] for e in exps1}
    ids2 = {e["id"] for e in exps2}
    assert ids1.isdisjoint(ids2)

    # Strict cross-tenant isolation: Creator 2 cannot touch Creator 1's experiments, routes, budgets, or spoof header
    target_exp = exps1[0]["id"]
    assert test_client.get(f"/api/v1/experiments/{target_exp}", headers=h2).status_code == 404
    assert test_client.get(f"/api/v1/experiments/{target_exp}/analytics", headers=h2).status_code == 404
    assert test_client.get(f"/api/v1/routes?experiment_id={target_exp}", headers=h2).status_code == 404
    assert (
        test_client.get(
            "/api/v1/experiments",
            headers={**h2, "X-Organization-Id": u1["organization_id"]},
        ).status_code
        == 403
    )

