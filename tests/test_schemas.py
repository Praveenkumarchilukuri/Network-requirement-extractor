from app.models.schemas import (
    NetworkRequirementSpec, BandwidthConstraint, LatencyConstraint,
    ReliabilityConstraint, QoSRequirements, ProtocolRequirements,
    SecurityRequirements, TopologyRequirements
)
from app.models.enums import TrafficClass, PriorityTier, TransportProtocol, EncryptionType, RedundancyModel

def test_default_schema_instantiation():
    spec = NetworkRequirementSpec(specification_title="Test Spec")
    assert spec.specification_title == "Test Spec"
    assert spec.traffic_profile.traffic_class == TrafficClass.BEST_EFFORT
    assert spec.bandwidth.guaranteed_mbps is None
    assert spec.protocols.transport_protocol == [TransportProtocol.TCP]
    assert spec.security.encryption == EncryptionType.NONE
    assert spec.topology.redundancy == RedundancyModel.NONE

def test_custom_schema_instantiation():
    spec = NetworkRequirementSpec(
        specification_title="5G URLLC",
        traffic_profile=QoSRequirements(traffic_class=TrafficClass.MISSION_CRITICAL_DATA, priority=PriorityTier.CRITICAL),
        bandwidth=BandwidthConstraint(guaranteed_mbps=100.0, peak_mbps=250.0),
        latency=LatencyConstraint(max_one_way_latency_ms=1.0, max_jitter_ms=0.2),
        reliability=ReliabilityConstraint(max_packet_loss_percent=0.001, availability_percent=99.999),
        protocols=ProtocolRequirements(transport_protocol=[TransportProtocol.UDP]),
        security=SecurityRequirements(encryption=EncryptionType.TLS_1_3),
        topology=TopologyRequirements(redundancy=RedundancyModel.ACTIVE_STANDBY)
    )
    assert spec.bandwidth.guaranteed_mbps == 100.0
    assert spec.latency.max_one_way_latency_ms == 1.0
    assert spec.reliability.availability_percent == 99.999
    assert spec.topology.redundancy == RedundancyModel.ACTIVE_STANDBY
