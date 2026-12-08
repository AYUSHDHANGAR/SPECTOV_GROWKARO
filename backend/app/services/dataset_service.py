from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from fastapi import HTTPException, UploadFile, status

from app.config import settings


def safe_upload_path(filename: str) -> Path:
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_upload_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(settings.allowed_upload_extensions))}",
        )
    return settings.upload_dir / f"{uuid4()}{ext}"


async def save_upload(file: UploadFile) -> Path:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing filename")

    destination = safe_upload_path(file.filename)
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    bytes_written = 0
    with destination.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            bytes_written += len(chunk)
            if bytes_written > max_bytes:
                destination.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Uploaded dataset exceeds size limit",
                )
            out.write(chunk)
    return destination


def load_raw_frame(path: str | Path) -> pd.DataFrame:
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(p)
    if ext == ".tsv":
        return pd.read_csv(p, sep="\t")
    if ext == ".xlsx":
        return pd.read_excel(p)
    raise ValueError("Unsupported dataset format")


def clean_and_validate_dataset(
    frame: pd.DataFrame,
    arm_columns: list[str] | None = None,
    allow_continuous: bool = False,
) -> pd.DataFrame:
    """Ported & hardened from GrowKaro dataset_service.clean_and_validate_dataset."""
    frame = frame.dropna(axis=1, how="all").dropna(axis=0, how="all")
    if arm_columns:
        missing = [c for c in arm_columns if c not in frame.columns]
        if missing:
            raise ValueError(f"Selected arm columns not found: {missing}")
        frame = frame[arm_columns]

    frame = frame.apply(pd.to_numeric, errors="coerce").dropna(axis=0, how="any")
    if frame.empty:
        raise ValueError("Dataset is empty after numeric cleaning.")

    if not allow_continuous:
        invalid_mask = ~frame.isin([0, 1])
        if invalid_mask.any().any():
            invalid_cols = frame.columns[invalid_mask.any()].astype(str).tolist()
            raise ValueError(
                f"Binary CTR dataset must contain only 0 and 1 values. Invalid columns: {invalid_cols}"
            )
        frame = frame.astype(int)
    else:
        frame = frame.astype(float)

    frame.columns = [str(c) for c in frame.columns]
    return frame


def load_dataset(
    path: str | Path,
    arm_columns: list[str] | None = None,
    allow_continuous: bool = False,
) -> pd.DataFrame:
    return clean_and_validate_dataset(
        load_raw_frame(path), arm_columns=arm_columns, allow_continuous=allow_continuous
    )


def dataset_statistics(frame: pd.DataFrame) -> dict[str, Any]:
    total_impressions = int(frame.shape[0] * frame.shape[1])
    total_clicks = float(frame.sum().sum())
    ad_stats = []
    for col in frame.columns:
        clicks = float(frame[col].sum())
        impressions = int(frame[col].shape[0])
        ad_stats.append(
            {
                "ad": str(col),
                "clicks": clicks,
                "impressions": impressions,
                "ctr": clicks / max(impressions, 1),
            }
        )
    return {
        "total_impressions": total_impressions,
        "total_clicks": total_clicks,
        "overall_ctr": total_clicks / max(total_impressions, 1),
        "ads": ad_stats,
        "best_dataset_ad": max(ad_stats, key=lambda x: x["ctr"]) if ad_stats else None,
    }


def compute_rank_budget_allocation(
    result_dict: dict[str, Any],
    total_budget: float,
    budget_algorithm: str = "rank_weighted",
) -> list[dict[str, Any]]:
    """GrowKaro budget allocation supporting rank_weighted, thompson_sampling, ucb, epsilon_greedy, softmax, and traditional_ab."""
    import math

    labels = result_dict.get("ad_labels", [])
    selections = result_dict.get("selections", [])
    rewards = result_dict.get("rewards_by_ad", [])
    k = len(labels)
    if k == 0 or total_budget <= 0:
        return []

    rows = []
    for idx, label in enumerate(labels):
        sel = int(selections[idx]) if idx < len(selections) else 0
        rew = float(rewards[idx]) if idx < len(rewards) else 0.0
        rows.append(
            {
                "arm": label,
                "selections": sel,
                "total_reward": rew,
                "empirical_rate": rew / max(sel, 1),
            }
        )
    rows.sort(key=lambda r: (r["empirical_rate"], r["selections"]), reverse=True)

    algo = (budget_algorithm or "rank_weighted").lower().replace("-", "_")
    raw_weights: list[float] = []
    for rank, row in enumerate(rows):
        ctr_pct = max(row["empirical_rate"] * 100.0, 0.01)
        if algo == "traditional_ab":
            raw_weights.append(1.0)
        elif algo == "thompson_sampling":
            power = max(1, k - rank)
            raw_weights.append(math.pow(ctr_pct, 1.8) * math.pow(power, 1.5))
        elif algo == "epsilon_greedy":
            raw_weights.append(9.0 if rank == 0 else 1.0 / max(1, k - 1))
        elif algo == "softmax":
            raw_weights.append(math.exp(min(ctr_pct / 2.0, 20.0)))
        elif algo == "ucb":
            raw_weights.append(ctr_pct * float(k - rank))
        else:
            raw_weights.append(float(k - rank))

    weight_sum = sum(raw_weights) or float(k)
    allocated = 0.0
    for rank, (row, raw_w) in enumerate(zip(rows, raw_weights, strict=True)):
        weight = raw_w / weight_sum
        if rank == k - 1:
            amount = round(max(0.0, total_budget - allocated), 2)
        else:
            amount = round(total_budget * weight, 2)
            allocated += amount
        row["rank"] = rank + 1
        row["share_pct"] = round(weight * 100.0, 2)
        row["allocated_budget"] = amount
        row["budget_algorithm"] = algo
    return rows


def generate_static_insights(result: dict[str, Any]) -> list[str]:
    """Ported from GrowKaro insight_service.generate_insights."""
    labels = result["ad_labels"]
    selections = result["selections"]
    rewards = result["rewards_by_ad"]
    best_idx = labels.index(result["best_ad"])
    rates = [r / max(s, 1) for r, s in zip(rewards, selections, strict=True)]
    sorted_rates = sorted(rates, reverse=True)
    lift = 0.0
    if len(sorted_rates) > 1 and sorted_rates[1] > 0:
        lift = (sorted_rates[0] - sorted_rates[1]) / sorted_rates[1] * 100.0

    insights = [
        f"Mode: {result.get('execution_mode', 'historical_replay')} — '{result['best_ad']}' emerged as top arm with {selections[best_idx]:,} selections.",
        f"Achieved {result['ctr'] * 100:.2f}% empirical reward rate ({result['total_reward']:,.1f} total reward, {result['regret']:,.1f} cumulative pseudo-regret).",
        f"Exploration share was {result['exploration_ratio'] * 100:.1f}% vs {result['exploitation_ratio'] * 100:.1f}% exploitation.",
    ]
    if lift > 0:
        insights.append(f"'{result['best_ad']}' outperformed the second arm by {lift:.1f}% observed reward rate.")
    if result.get("convergence_round"):
        insights.append(f"Dominant arm (>80% trailing share) stabilized around round {result['convergence_round']:,}.")
    return insights
