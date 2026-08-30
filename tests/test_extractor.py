from app.services.extractor import HybridExtractor, RuleBasedExtractor, LLMExtractor
from app.models.enums import TrafficClass, EncryptionType, RedundancyModel

SAMPLE_TEXT = "High-Frequency Trading WAN requires 10 Gbps guaranteed bandwidth with peak 40 Gbps. One-way latency under 0.5 ms and jitter under 50 us. 99.9999% availability with MACsec encryption and Active-Active optical paths."

def test_rule_based_extractor():
    spec = RuleBasedExtractor.extract(SAMPLE_TEXT)
    assert spec.bandwidth.guaranteed_mbps == 10000.0
    assert spec.bandwidth.peak_mbps == 40000.0
    assert spec.latency.max_one_way_latency_ms == 0.5
    assert spec.latency.max_jitter_ms == 0.05
    assert spec.security.encryption == EncryptionType.MACSEC
    assert spec.topology.redundancy == RedundancyModel.ACTIVE_ACTIVE

def test_hybrid_extractor():
    spec = HybridExtractor.extract(SAMPLE_TEXT)
    assert spec.metadata.extraction_method == "hybrid"
    assert spec.metadata.confidence_score >= 0.85
    assert spec.traffic_profile.traffic_class == TrafficClass.MISSION_CRITICAL_DATA
    assert spec.bandwidth.guaranteed_mbps == 10000.0
    assert spec.validation.is_valid is True
