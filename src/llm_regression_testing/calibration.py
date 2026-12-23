"""Measure judge agreement against a labelled calibration set."""

from __future__ import annotations

from pathlib import Path

import yaml

from llm_regression_testing.models import CalibrationReport, ConfusionMatrix, JudgeLabel
from llm_regression_testing.stats import agreement_rate, cohens_kappa, pearson_corr


def load_labels(path: str | Path) -> list[JudgeLabel]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("calibration file must contain a labels list")
    if "labels" in raw:
        return [JudgeLabel.model_validate(item) for item in raw["labels"]]
    if "items" in raw:
        labels: list[JudgeLabel] = []
        for item in raw["items"]:
            labels.append(
                JudgeLabel(
                    case_id=str(item["id"]),
                    human_score=float(item["human_score"]),
                    human_pass=bool(item["human_pass"]),
                    notes=str(item.get("notes") or ""),
                )
            )
        return labels
    raise ValueError("calibration file must contain a labels list")


def load_calibration_items(path: str | Path) -> list[dict[str, object]]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "items" not in raw:
        raise ValueError("calibration file must contain an items list")
    items = raw["items"]
    if not isinstance(items, list):
        raise ValueError("calibration items must be a list")
    return items


def calibrate(
    labels: list[JudgeLabel],
    judge_scores: dict[str, float],
    *,
    pass_threshold: float = 0.6,
    labels_source: str = "repository author labels",
    judge: str = "heuristic",
) -> CalibrationReport:
    paired_human_pass: list[bool] = []
    paired_judge_pass: list[bool] = []
    human_scores: list[float] = []
    model_scores: list[float] = []
    for label in labels:
        if label.case_id not in judge_scores:
            continue
        score = judge_scores[label.case_id]
        paired_human_pass.append(label.human_pass)
        paired_judge_pass.append(score >= pass_threshold)
        human_scores.append(label.human_score)
        model_scores.append(score)
    if not paired_human_pass:
        raise ValueError("no overlapping calibration cases")
    confusion = ConfusionMatrix()
    for human, pred in zip(paired_human_pass, paired_judge_pass, strict=True):
        if human and pred:
            confusion.true_pass_pred_pass += 1
        elif human and not pred:
            confusion.true_pass_pred_fail += 1
        elif not human and pred:
            confusion.true_fail_pred_pass += 1
        else:
            confusion.true_fail_pred_fail += 1
    return CalibrationReport(
        n=len(paired_human_pass),
        agreement=agreement_rate(paired_human_pass, paired_judge_pass),
        cohens_kappa=cohens_kappa(paired_human_pass, paired_judge_pass),
        pearson=pearson_corr(human_scores, model_scores),
        labels_source=labels_source,
        judge=judge,
        confusion=confusion,
    )
