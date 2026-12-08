from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.simulation import (
    compare_static_algorithms,
    run_self_optimizing_graph_benchmark,
    run_synthetic_routing_benchmark,
)
from app.services.dataset_service import load_dataset


def main() -> None:
    csv_path = ROOT / "experiments" / "datasets" / "advertisement_ctr_binary.csv"
    frame = load_dataset(csv_path)
    static_comp = compare_static_algorithms(frame)
    static_summary = {
        algo: {
            "execution_mode": data["execution_mode"],
            "ctr_pct": round(data["ctr"] * 100.0, 2),
            "total_reward": round(data["total_reward"], 1),
            "regret": round(data["regret"], 1),
            "best_ad": data["best_ad"],
            "convergence_round": data["convergence_round"],
        }
        for algo, data in static_comp.items()
    }
    routing_bench = run_synthetic_routing_benchmark(rounds=400, budget_limit=5.0, seed=42)
    graph_bench = run_self_optimizing_graph_benchmark(rounds=300, budget_limit=3.0, seed=42)
    output = {
        "static_growkaro_10k_replay": static_summary,
        "synthetic_inference_routing_benchmark": routing_bench,
        "self_optimizing_graph_benchmark": graph_bench,
    }
    out_path = ROOT / "experiments" / "benchmarks" / "latest_benchmark_results.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
