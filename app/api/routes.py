from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Query, Body, Response
from pydantic import BaseModel
from app.models.schemas import NetworkRequirementSpec, ValidationFeedback
from app.models.evaluation import EvaluationReport
from app.services.extractor import HybridExtractor, RuleBasedExtractor, LLMExtractor
from app.services.validator import RequirementValidator
from app.services.evaluator import BenchmarkEvaluator
from app.services.exporter import RequirementExporter
from app.data.sample_specs import get_sample_specifications
from app.config import settings

router = APIRouter(prefix="/api/v1", tags=["Extraction & Evaluation"])

class ExtractRequest(BaseModel):
    text: str
    method: str = "hybrid" # "hybrid", "rule_based", "llm"
    provider: Optional[str] = None

class ExportRequest(BaseModel):
    spec: NetworkRequirementSpec
    format: str = "json" # "json", "yaml", "yang"

@router.post("/extract", response_model=NetworkRequirementSpec)
def extract_requirements(request: ExtractRequest):
    """Extract structured network requirements from raw text specifications."""
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Specification text cannot be empty.")
    
    m = request.method.lower()
    if m == "rule_based":
        spec = RuleBasedExtractor.extract(request.text)
    elif m == "llm":
        spec = LLMExtractor.extract(request.text, provider=request.provider)
    else:
        spec = HybridExtractor.extract(request.text, provider=request.provider)
        
    return spec

@router.post("/validate", response_model=ValidationFeedback)
def validate_spec(spec: NetworkRequirementSpec):
    """Run semantic consistency and domain constraint validations on a specification."""
    return RequirementValidator.validate_spec(spec)

@router.post("/auto-repair", response_model=NetworkRequirementSpec)
def auto_repair_spec(spec: NetworkRequirementSpec):
    """Heuristically repairs common specification conflicts and re-validates."""
    return RequirementValidator.auto_repair_spec(spec)

@router.api_route("/evaluate", methods=["GET", "POST"], response_model=EvaluationReport)
def run_benchmark_evaluation(
    method: str = Query("hybrid", description="Extraction method to benchmark: 'hybrid', 'rule_based', or 'llm'"),
    provider: Optional[str] = Query(None, description="LLM provider: 'mock', 'gemini', 'openai'")
):
    """Run extraction benchmark across the gold-standard annotated technical specification dataset."""
    try:
        report = BenchmarkEvaluator.evaluate_benchmark(method=method, provider=provider)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Benchmark evaluation failed: {str(e)}")

@router.get("/samples")
def get_samples():
    """Retrieve pre-annotated real-world sample technical specifications."""
    return get_sample_specifications()

@router.post("/export")
def export_specification(request: ExportRequest):
    """Export specification to JSON, YAML, or IETF YANG data model."""
    fmt = request.format.lower()
    if fmt == "json":
        content = RequirementExporter.to_json(request.spec)
        media_type = "application/json"
    elif fmt in ["yaml", "yml"]:
        content = RequirementExporter.to_yaml(request.spec)
        media_type = "text/yaml"
    elif fmt == "yang":
        content = RequirementExporter.to_yang(request.spec)
        media_type = "text/plain"
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {fmt}. Use 'json', 'yaml', or 'yang'.")
        
    return Response(content=content, media_type=media_type)

@router.get("/health")
def health_check():
    """System health check and runtime configuration status."""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "default_provider": settings.DEFAULT_LLM_PROVIDER,
        "openai_configured": bool(settings.OPENAI_API_KEY),
        "gemini_configured": bool(settings.GEMINI_API_KEY)
    }
