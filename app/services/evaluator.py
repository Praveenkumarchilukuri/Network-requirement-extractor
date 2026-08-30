import json
import os
import time
from typing import List, Dict, Any, Optional
from app.models.schemas import NetworkRequirementSpec
from app.models.evaluation import (
    FieldEvaluationResult, SampleEvaluation, MetricScore, EvaluationReport
)
from app.services.extractor import HybridExtractor, RuleBasedExtractor, LLMExtractor

class BenchmarkEvaluator:
    @staticmethod
    def load_dataset(dataset_path: Optional[str] = None) -> List[Dict[str, Any]]:
        if not dataset_path:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            dataset_path = os.path.join(base_dir, "data", "gold_standard_dataset.json")
        with open(dataset_path, "r", encoding="utf-8") as f:
            return json.load(f)

    @classmethod
    def evaluate_field(cls, field_name: str, ground_truth: Any, predicted: Any, tolerance_pct: float = 5.0) -> FieldEvaluationResult:
        if ground_truth is None and predicted is None:
            return FieldEvaluationResult(
                field_name=field_name,
                ground_truth=None,
                predicted=None,
                is_match=True,
                match_type="exact",
                score=1.0
            )
        if ground_truth is None or predicted is None:
            return FieldEvaluationResult(
                field_name=field_name,
                ground_truth=ground_truth,
                predicted=predicted,
                is_match=False,
                match_type="missing",
                score=0.0
            )

        # Numerical comparison with tolerance band
        if isinstance(ground_truth, (int, float)) and isinstance(predicted, (int, float)):
            gt_val = float(ground_truth)
            pred_val = float(predicted)
            if gt_val == 0:
                is_match = pred_val == 0
            else:
                diff_pct = abs(pred_val - gt_val) / abs(gt_val) * 100.0
                is_match = diff_pct <= tolerance_pct
            
            return FieldEvaluationResult(
                field_name=field_name,
                ground_truth=gt_val,
                predicted=pred_val,
                is_match=is_match,
                match_type="numeric_tolerance" if is_match else "mismatch",
                score=1.0 if is_match else 0.0
            )

        # List/Set comparison (e.g. transport protocols, compliance tags)
        if isinstance(ground_truth, list) and isinstance(predicted, list):
            gt_set = set(str(x).upper() for x in ground_truth)
            pred_set = set(str(x).upper() for x in predicted)
            intersection = gt_set.intersection(pred_set)
            is_match = gt_set == pred_set
            score = len(intersection) / max(len(gt_set), 1) if gt_set else (1.0 if not pred_set else 0.0)
            return FieldEvaluationResult(
                field_name=field_name,
                ground_truth=ground_truth,
                predicted=predicted,
                is_match=is_match,
                match_type="exact" if is_match else ("partial_set" if score > 0 else "mismatch"),
                score=score
            )

        # Categorical String / Enum comparison
        gt_str = str(ground_truth).strip().lower()
        pred_str = str(predicted).strip().lower()
        is_match = (gt_str == pred_str) or (gt_str in pred_str) or (pred_str in gt_str)
        return FieldEvaluationResult(
            field_name=field_name,
            ground_truth=ground_truth,
            predicted=predicted,
            is_match=is_match,
            match_type="categorical" if is_match else "mismatch",
            score=1.0 if is_match else 0.0
        )

    @classmethod
    def evaluate_benchmark(cls, method: str = "hybrid", provider: Optional[str] = None, dataset_path: Optional[str] = None) -> EvaluationReport:
        dataset = cls.load_dataset(dataset_path)
        sample_results: List[SampleEvaluation] = []
        
        field_stats: Dict[str, Dict[str, int]] = {} # field -> {tp, fp, fn, total}
        total_time = 0.0
        valid_schema_count = 0

        target_fields = [
            ("traffic_class", lambda s: s.traffic_profile.traffic_class.value),
            ("priority", lambda s: s.traffic_profile.priority.value),
            ("guaranteed_mbps", lambda s: s.bandwidth.guaranteed_mbps),
            ("peak_mbps", lambda s: s.bandwidth.peak_mbps),
            ("max_one_way_latency_ms", lambda s: s.latency.max_one_way_latency_ms),
            ("max_jitter_ms", lambda s: s.latency.max_jitter_ms),
            ("max_packet_loss_percent", lambda s: s.reliability.max_packet_loss_percent),
            ("availability_percent", lambda s: s.reliability.availability_percent),
            ("transport_protocol", lambda s: [p.value for p in s.protocols.transport_protocol]),
            ("application_protocol", lambda s: s.protocols.application_protocol.value if s.protocols.application_protocol else None),
            ("encryption", lambda s: s.security.encryption.value),
            ("redundancy", lambda s: s.topology.redundancy.value),
        ]

        for sample in dataset:
            text = sample["raw_text"]
            gt = sample["ground_truth"]
            spec_id = sample.get("id", f"sample-{len(sample_results)+1}")
            title = sample.get("title", "Spec")
            category = sample.get("category", "General")

            t0 = time.perf_counter()
            if method == "rule_based":
                pred_spec = RuleBasedExtractor.extract(text)
            elif method == "llm":
                pred_spec = LLMExtractor.extract(text, provider=provider)
            else:
                pred_spec = HybridExtractor.extract(text, provider=provider)
            dt_ms = (time.perf_counter() - t0) * 1000
            total_time += dt_ms

            schema_valid = isinstance(pred_spec, NetworkRequirementSpec)
            if schema_valid:
                valid_schema_count += 1

            sample_field_res: Dict[str, FieldEvaluationResult] = {}
            matched_count = 0
            total_eval_fields = 0

            for fname, getter in target_fields:
                gt_val = gt.get(fname)
                pred_val = getter(pred_spec)
                eval_res = cls.evaluate_field(fname, gt_val, pred_val)
                sample_field_res[fname] = eval_res

                if fname not in field_stats:
                    field_stats[fname] = {"tp": 0, "fp": 0, "fn": 0, "total": 0}
                
                field_stats[fname]["total"] += 1
                if eval_res.is_match:
                    field_stats[fname]["tp"] += 1
                    matched_count += 1
                else:
                    if eval_res.predicted is not None and eval_res.ground_truth is None:
                        field_stats[fname]["fp"] += 1
                    elif eval_res.predicted is None and eval_res.ground_truth is not None:
                        field_stats[fname]["fn"] += 1
                    else:
                        field_stats[fname]["fp"] += 1
                        field_stats[fname]["fn"] += 1

                total_eval_fields += 1

            p = matched_count / total_eval_fields if total_eval_fields else 1.0
            r = matched_count / total_eval_fields if total_eval_fields else 1.0
            f1 = (2 * p * r) / (p + r) if (p + r) > 0 else 0.0

            sample_results.append(SampleEvaluation(
                spec_id=spec_id,
                title=title,
                category=category,
                schema_valid=schema_valid,
                fields=sample_field_res,
                sample_precision=round(p, 4),
                sample_recall=round(r, 4),
                sample_f1=round(f1, 4),
                processing_time_ms=round(dt_ms, 2)
            ))

        # Compute aggregate per-field and overall metrics
        per_field_metrics: Dict[str, MetricScore] = {}
        total_tp = sum(stats["tp"] for stats in field_stats.values())
        total_fp = sum(stats["fp"] for stats in field_stats.values())
        total_fn = sum(stats["fn"] for stats in field_stats.values())

        for fname, stats in field_stats.items():
            tp = stats["tp"]
            fp = stats["fp"]
            fn = stats["fn"]
            prec = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
            rec = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if fp == 0 else 0.0)
            f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
            per_field_metrics[fname] = MetricScore(
                precision=round(prec, 4),
                recall=round(rec, 4),
                f1_score=round(f1, 4),
                total_evaluated=stats["total"]
            )

        overall_prec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
        overall_rec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
        overall_f1 = (2 * overall_prec * overall_rec) / (overall_prec + overall_rec) if (overall_prec + overall_rec) > 0 else 0.0
        schema_compliance = valid_schema_count / len(dataset) if dataset else 1.0
        avg_lat = total_time / len(dataset) if dataset else 0.0

        # Numeric and Categorical subset F1
        numeric_fields = ["guaranteed_mbps", "peak_mbps", "max_one_way_latency_ms", "max_jitter_ms", "max_packet_loss_percent", "availability_percent"]
        cat_fields = ["traffic_class", "priority", "transport_protocol", "application_protocol", "encryption", "redundancy"]

        num_f1s = [per_field_metrics[f].f1_score for f in numeric_fields if f in per_field_metrics]
        cat_f1s = [per_field_metrics[f].f1_score for f in cat_fields if f in per_field_metrics]

        return EvaluationReport(
            total_samples=len(dataset),
            schema_compliance_rate=round(schema_compliance, 4),
            overall_precision=round(overall_prec, 4),
            overall_recall=round(overall_rec, 4),
            overall_f1=round(overall_f1, 4),
            numeric_tolerance_f1=round(sum(num_f1s) / len(num_f1s), 4) if num_f1s else 0.0,
            categorical_f1=round(sum(cat_f1s) / len(cat_f1s), 4) if cat_f1s else 0.0,
            avg_latency_ms=round(avg_lat, 2),
            per_field_metrics=per_field_metrics,
            sample_evaluations=sample_results
        )
