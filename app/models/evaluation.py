from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class FieldEvaluationResult(BaseModel):
    field_name: str
    ground_truth: Any
    predicted: Any
    is_match: bool
    match_type: str # "exact", "numeric_tolerance", "categorical", "partial_set", "missing"
    score: float = 1.0 # 0.0 to 1.0

class SampleEvaluation(BaseModel):
    spec_id: str
    title: str
    category: str
    schema_valid: bool
    fields: Dict[str, FieldEvaluationResult] = Field(default_factory=dict)
    sample_precision: float = 0.0
    sample_recall: float = 0.0
    sample_f1: float = 0.0
    processing_time_ms: float = 0.0

class MetricScore(BaseModel):
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    total_evaluated: int = 0

class EvaluationReport(BaseModel):
    total_samples: int
    schema_compliance_rate: float
    overall_precision: float
    overall_recall: float
    overall_f1: float
    numeric_tolerance_f1: float
    categorical_f1: float
    avg_latency_ms: float
    per_field_metrics: Dict[str, MetricScore] = Field(default_factory=dict)
    sample_evaluations: List[SampleEvaluation] = Field(default_factory=list)
