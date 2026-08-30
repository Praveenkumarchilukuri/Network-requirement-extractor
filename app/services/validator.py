from typing import List, Tuple
from app.models.schemas import NetworkRequirementSpec, ValidationFeedback
from app.models.enums import TrafficClass, RedundancyModel, PriorityTier

class RequirementValidator:
    @classmethod
    def validate_spec(cls, spec: NetworkRequirementSpec) -> ValidationFeedback:
        errors: List[str] = []
        warnings: List[str] = []
        suggestions: List[str] = []

        # 1. Bandwidth consistency checks
        if spec.bandwidth.guaranteed_mbps is not None and spec.bandwidth.peak_mbps is not None:
            if spec.bandwidth.peak_mbps < spec.bandwidth.guaranteed_mbps:
                errors.append(
                    f"Peak bandwidth ({spec.bandwidth.peak_mbps} Mbps) cannot be less than "
                    f"guaranteed bandwidth ({spec.bandwidth.guaranteed_mbps} Mbps)."
                )
                suggestions.append(f"Adjust peak bandwidth to be at least {spec.bandwidth.guaranteed_mbps} Mbps.")

        if spec.bandwidth.guaranteed_mbps is not None and spec.bandwidth.guaranteed_mbps <= 0:
            errors.append("Guaranteed bandwidth must be greater than 0 Mbps.")

        # 2. Latency and Jitter consistency
        lat = spec.latency.max_one_way_latency_ms
        rtt = spec.latency.max_rtt_ms
        jitter = spec.latency.max_jitter_ms

        if jitter is not None:
            if lat is not None and jitter >= lat:
                errors.append(
                    f"Max jitter ({jitter} ms) must be strictly less than maximum one-way latency ({lat} ms)."
                )
                suggestions.append("Verify if jitter and latency units were transposed in the specification.")
            elif rtt is not None and jitter >= (rtt / 2.0):
                warnings.append(
                    f"Max jitter ({jitter} ms) is unusually high relative to RTT ({rtt} ms)."
                )

        if lat is not None and rtt is not None:
            if rtt < lat:
                errors.append(
                    f"Round-Trip Time ({rtt} ms) cannot be less than one-way latency ({lat} ms)."
                )

        # 3. Packet Loss checks
        if spec.reliability.max_packet_loss_percent is not None:
            loss = spec.reliability.max_packet_loss_percent
            if loss < 0.0 or loss > 100.0:
                errors.append(f"Packet loss percentage ({loss}%) must be between 0.0% and 100.0%.")
            elif loss > 5.0 and spec.traffic_profile.traffic_class in [TrafficClass.VOICE, TrafficClass.MISSION_CRITICAL_DATA]:
                warnings.append(
                    f"Packet loss allowance of {loss}% is too high for {spec.traffic_profile.traffic_class.value} traffic."
                )

        # 4. High Availability vs Redundancy checks
        if spec.reliability.availability_percent is not None:
            avail = spec.reliability.availability_percent
            if avail < 0.0 or avail > 100.0:
                errors.append(f"Availability percentage ({avail}%) must be between 0.0% and 100.0%.")
            elif avail >= 99.99 and spec.topology.redundancy == RedundancyModel.NONE:
                warnings.append(
                    f"Target availability of {avail}% requires link/path redundancy, but redundancy is set to NONE."
                )
                suggestions.append("Configure Active-Standby or ECMP redundancy to meet SLA requirements.")

        # 5. Traffic Class & Latency constraints
        if spec.traffic_profile.traffic_class == TrafficClass.VOICE:
            if lat is not None and lat > 150.0:
                warnings.append(f"ITU-T G.114 recommends voice one-way latency <= 150 ms; current is {lat} ms.")
        elif spec.traffic_profile.traffic_class == TrafficClass.MISSION_CRITICAL_DATA:
            if lat is not None and lat > 50.0:
                warnings.append(f"Mission-critical data typically demands low latency (<= 50 ms); current is {lat} ms.")

        # 6. MTU Validation
        if spec.topology.mtu_bytes is not None:
            mtu = spec.topology.mtu_bytes
            if mtu < 68 or mtu > 9216:
                errors.append(f"MTU size ({mtu} bytes) is outside valid IP range (68 - 9216 bytes).")

        is_valid = len(errors) == 0
        return ValidationFeedback(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            suggestions=suggestions
        )

    @classmethod
    def auto_repair_spec(cls, spec: NetworkRequirementSpec) -> NetworkRequirementSpec:
        """Heuristically repairs common specification contradictions."""
        # Repair Peak < Guaranteed
        if spec.bandwidth.guaranteed_mbps and spec.bandwidth.peak_mbps:
            if spec.bandwidth.peak_mbps < spec.bandwidth.guaranteed_mbps:
                spec.bandwidth.peak_mbps = spec.bandwidth.guaranteed_mbps

        # Repair High Availability missing redundancy
        if spec.reliability.availability_percent and spec.reliability.availability_percent >= 99.99:
            if spec.topology.redundancy == RedundancyModel.NONE:
                spec.topology.redundancy = RedundancyModel.ACTIVE_STANDBY

        # Recalculate validation feedback
        spec.validation = cls.validate_spec(spec)
        return spec
