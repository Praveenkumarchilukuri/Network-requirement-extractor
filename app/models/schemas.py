from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from .enums import (
    TrafficClass, FlowDirection, TransportProtocol, ApplicationProtocol,
    IPVersion, EncryptionType, RedundancyModel, PriorityTier, DSCPClass
)

class BandwidthConstraint(BaseModel):
    guaranteed_mbps: Optional[float] = Field(
        None, description="Committed Information Rate (CIR) / guaranteed bandwidth normalized in Mbps"
    )
    peak_mbps: Optional[float] = Field(
        None, description="Peak Information Rate (PIR) / maximum burst bandwidth normalized in Mbps"
    )
    burst_size_kb: Optional[float] = Field(
        None, description="Committed Burst Size (CBS) in Kilobytes"
    )
    raw_text: Optional[str] = Field(
        None, description="Original raw snippet extracted from text"
    )

class LatencyConstraint(BaseModel):
    max_one_way_latency_ms: Optional[float] = Field(
        None, description="Maximum permissible one-way transit latency in milliseconds"
    )
    max_rtt_ms: Optional[float] = Field(
        None, description="Maximum permissible Round-Trip Time (RTT) in milliseconds"
    )
    max_jitter_ms: Optional[float] = Field(
        None, description="Maximum permissible packet delay variation (jitter) in milliseconds"
    )
    raw_text: Optional[str] = Field(
        None, description="Original raw snippet extracted from text"
    )

class ReliabilityConstraint(BaseModel):
    max_packet_loss_percent: Optional[float] = Field(
        None, description="Maximum allowable packet drop percentage (0.0 to 100.0%)"
    )
    availability_percent: Optional[float] = Field(
        None, description="Target service availability SLA percentage (e.g. 99.999%)"
    )
    mttr_minutes: Optional[float] = Field(
        None, description="Target Mean Time To Repair / recovery in minutes"
    )
    raw_text: Optional[str] = Field(
        None, description="Original raw snippet extracted from text"
    )

class QoSRequirements(BaseModel):
    traffic_class: TrafficClass = Field(
        TrafficClass.BEST_EFFORT, description="Categorical classification of network traffic"
    )
    flow_direction: FlowDirection = Field(
        FlowDirection.BIDIRECTIONAL, description="Traffic flow symmetry"
    )
    priority: PriorityTier = Field(
        PriorityTier.MEDIUM, description="Relative priority class"
    )
    dscp: Optional[DSCPClass] = Field(
        None, description="Differentiated Services Code Point QoS marking"
    )
    cos_pcp: Optional[int] = Field(
        None, ge=0, le=7, description="Layer 2 802.1p Class of Service / Priority Code Point (0-7)"
    )

class ProtocolRequirements(BaseModel):
    ip_version: IPVersion = Field(
        IPVersion.IPV4, description="Target IP addressing version"
    )
    transport_protocol: List[TransportProtocol] = Field(
        default_factory=lambda: [TransportProtocol.TCP],
        description="List of transport layer protocols"
    )
    application_protocol: Optional[ApplicationProtocol] = Field(
        None, description="Identified Layer 7 application protocol"
    )
    destination_ports: List[int] = Field(
        default_factory=list, description="Explicit destination port numbers"
    )
    port_ranges: List[str] = Field(
        default_factory=list, description="Port ranges e.g. ['50000-50100']"
    )

class SecurityRequirements(BaseModel):
    encryption: EncryptionType = Field(
        EncryptionType.NONE, description="Required payload / transit encryption"
    )
    authentication_required: bool = Field(
        False, description="Whether mutual or endpoint authentication is mandatory"
    )
    vpn_isolation: bool = Field(
        False, description="Requirement for dedicated VRF or IPsec/MPLS VPN isolation"
    )
    compliance_tags: List[str] = Field(
        default_factory=list, description="Compliance frameworks identified (e.g. HIPAA, PCI-DSS, FedRAMP)"
    )

class TopologyRequirements(BaseModel):
    source_zone: Optional[str] = Field(
        None, description="Source domain, VPC, or physical site"
    )
    destination_zone: Optional[str] = Field(
        None, description="Destination domain, VPC, or cloud region"
    )
    mtu_bytes: Optional[int] = Field(
        1500, description="Maximum Transmission Unit in bytes (e.g. 1500 or 9000 Jumbo)"
    )
    redundancy: RedundancyModel = Field(
        RedundancyModel.NONE, description="Target path or link redundancy architecture"
    )
    multicast: bool = Field(
        False, description="Whether multicast routing (IGMP/PIM) is required"
    )

class ExtractionMetadata(BaseModel):
    source_document: Optional[str] = "input_text"
    extraction_method: str = "hybrid" # "hybrid", "llm", "rule_based"
    confidence_score: float = Field(0.85, ge=0.0, le=1.0)
    entities_detected: int = 0
    processing_time_ms: float = 0.0
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None

class ValidationFeedback(BaseModel):
    is_valid: bool = True
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)

class NetworkRequirementSpec(BaseModel):
    id: Optional[str] = None
    specification_title: str = "Extracted Network Requirement Specification"
    document_category: str = "General Technical Specification"
    traffic_profile: QoSRequirements = Field(default_factory=QoSRequirements)
    bandwidth: BandwidthConstraint = Field(default_factory=BandwidthConstraint)
    latency: LatencyConstraint = Field(default_factory=LatencyConstraint)
    reliability: ReliabilityConstraint = Field(default_factory=ReliabilityConstraint)
    protocols: ProtocolRequirements = Field(default_factory=ProtocolRequirements)
    security: SecurityRequirements = Field(default_factory=SecurityRequirements)
    topology: TopologyRequirements = Field(default_factory=TopologyRequirements)
    metadata: ExtractionMetadata = Field(default_factory=ExtractionMetadata)
    validation: ValidationFeedback = Field(default_factory=ValidationFeedback)
