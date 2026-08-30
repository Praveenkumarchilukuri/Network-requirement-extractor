import time
import uuid
from typing import Optional, Dict, Any
from app.models.schemas import (
    NetworkRequirementSpec, BandwidthConstraint, LatencyConstraint,
    ReliabilityConstraint, QoSRequirements, ProtocolRequirements,
    SecurityRequirements, TopologyRequirements, ExtractionMetadata
)
from app.models.enums import (
    TrafficClass, FlowDirection, TransportProtocol, ApplicationProtocol,
    IPVersion, EncryptionType, RedundancyModel, PriorityTier, DSCPClass
)
from app.services.normalizer import UnitNormalizer
from app.services.validator import RequirementValidator
from app.services.llm_client import get_llm_client, BaseLLMClient

class RuleBasedExtractor:
    @classmethod
    def extract(cls, text: str) -> NetworkRequirementSpec:
        start_time = time.perf_counter()
        from app.services.llm_client import MockLLMClient
        mock = MockLLMClient()
        data = mock.extract_structured_requirements(text)
        
        spec = NetworkRequirementSpec(**data)
        spec.id = str(uuid.uuid4())
        spec.metadata.extraction_method = "rule_based"
        spec.metadata.processing_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
        
        # Calculate entities detected
        count = 0
        if spec.bandwidth.guaranteed_mbps is not None: count += 1
        if spec.bandwidth.peak_mbps is not None: count += 1
        if spec.latency.max_one_way_latency_ms is not None: count += 1
        if spec.latency.max_jitter_ms is not None: count += 1
        if spec.reliability.max_packet_loss_percent is not None: count += 1
        if spec.reliability.availability_percent is not None: count += 1
        if spec.protocols.application_protocol is not None: count += 1
        if spec.security.encryption != EncryptionType.NONE: count += 1
        if spec.topology.redundancy != RedundancyModel.NONE: count += 1
        spec.metadata.entities_detected = count
        
        spec.validation = RequirementValidator.validate_spec(spec)
        return spec

class LLMExtractor:
    @classmethod
    def extract(cls, text: str, provider: Optional[str] = None) -> NetworkRequirementSpec:
        start_time = time.perf_counter()
        client = get_llm_client(provider)
        raw_data = client.extract_structured_requirements(text)
        
        spec = NetworkRequirementSpec(**raw_data)
        spec.id = str(uuid.uuid4())
        spec.metadata.extraction_method = "llm"
        spec.metadata.llm_provider = provider or "default"
        spec.metadata.processing_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
        
        spec.validation = RequirementValidator.validate_spec(spec)
        return spec

class HybridExtractor:
    @classmethod
    def extract(cls, text: str, provider: Optional[str] = None) -> NetworkRequirementSpec:
        start_time = time.perf_counter()
        
        # 1. Deterministic Rule Extraction for high-precision numerical anchors
        rule_spec = RuleBasedExtractor.extract(text)
        
        # 2. LLM Extraction for deep contextual understanding
        llm_spec = LLMExtractor.extract(text, provider=provider)
        
        # 3. Reconcile / Fuse
        # Use LLM categorization with fallback to rule anchors
        fused = llm_spec
        
        # Ensure numerical values from rules take precedence if LLM missed them
        if fused.bandwidth.guaranteed_mbps is None and rule_spec.bandwidth.guaranteed_mbps is not None:
            fused.bandwidth.guaranteed_mbps = rule_spec.bandwidth.guaranteed_mbps
        if fused.latency.max_one_way_latency_ms is None and rule_spec.latency.max_one_way_latency_ms is not None:
            fused.latency.max_one_way_latency_ms = rule_spec.latency.max_one_way_latency_ms
        if fused.latency.max_jitter_ms is None and rule_spec.latency.max_jitter_ms is not None:
            fused.latency.max_jitter_ms = rule_spec.latency.max_jitter_ms
        if fused.reliability.max_packet_loss_percent is None and rule_spec.reliability.max_packet_loss_percent is not None:
            fused.reliability.max_packet_loss_percent = rule_spec.reliability.max_packet_loss_percent
        if fused.reliability.availability_percent is None and rule_spec.reliability.availability_percent is not None:
            fused.reliability.availability_percent = rule_spec.reliability.availability_percent
            
        fused.metadata.extraction_method = "hybrid"
        fused.metadata.processing_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
        
        # Compute confidence score
        score = 0.70
        if fused.bandwidth.guaranteed_mbps is not None: score += 0.06
        if fused.latency.max_one_way_latency_ms is not None: score += 0.06
        if fused.latency.max_jitter_ms is not None: score += 0.04
        if fused.reliability.availability_percent is not None: score += 0.04
        if fused.protocols.application_protocol is not None: score += 0.05
        if fused.security.encryption != EncryptionType.NONE: score += 0.03
        if fused.topology.redundancy != RedundancyModel.NONE: score += 0.02
        fused.metadata.confidence_score = min(0.99, round(score, 2))
        
        # Validate fused result
        fused.validation = RequirementValidator.validate_spec(fused)
        return fused
