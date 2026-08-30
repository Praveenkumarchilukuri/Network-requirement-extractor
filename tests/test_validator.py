from app.models.schemas import NetworkRequirementSpec, BandwidthConstraint, LatencyConstraint, ReliabilityConstraint, TopologyRequirements
from app.models.enums import RedundancyModel
from app.services.validator import RequirementValidator

def test_validator_clean_spec():
    spec = NetworkRequirementSpec(
        bandwidth=BandwidthConstraint(guaranteed_mbps=100.0, peak_mbps=200.0),
        latency=LatencyConstraint(max_one_way_latency_ms=20.0, max_jitter_ms=5.0),
        reliability=ReliabilityConstraint(max_packet_loss_percent=0.1, availability_percent=99.9)
    )
    val = RequirementValidator.validate_spec(spec)
    assert val.is_valid is True
    assert len(val.errors) == 0

def test_validator_jitter_exceeds_latency_error():
    spec = NetworkRequirementSpec(
        latency=LatencyConstraint(max_one_way_latency_ms=10.0, max_jitter_ms=25.0)
    )
    val = RequirementValidator.validate_spec(spec)
    assert val.is_valid is False
    assert any("jitter" in e.lower() for e in val.errors)

def test_validator_peak_less_than_guaranteed_error():
    spec = NetworkRequirementSpec(
        bandwidth=BandwidthConstraint(guaranteed_mbps=500.0, peak_mbps=100.0)
    )
    val = RequirementValidator.validate_spec(spec)
    assert val.is_valid is False
    assert any("peak bandwidth" in e.lower() for e in val.errors)

def test_validator_high_availability_missing_redundancy_warning():
    spec = NetworkRequirementSpec(
        reliability=ReliabilityConstraint(availability_percent=99.999),
        topology=TopologyRequirements(redundancy=RedundancyModel.NONE)
    )
    val = RequirementValidator.validate_spec(spec)
    assert val.is_valid is True # Warnings do not invalidate
    assert any("redundancy" in w.lower() for w in val.warnings)

def test_auto_repair():
    spec = NetworkRequirementSpec(
        bandwidth=BandwidthConstraint(guaranteed_mbps=500.0, peak_mbps=100.0),
        reliability=ReliabilityConstraint(availability_percent=99.999),
        topology=TopologyRequirements(redundancy=RedundancyModel.NONE)
    )
    repaired = RequirementValidator.auto_repair_spec(spec)
    assert repaired.bandwidth.peak_mbps == 500.0
    assert repaired.topology.redundancy == RedundancyModel.ACTIVE_STANDBY
    assert repaired.validation.is_valid is True
