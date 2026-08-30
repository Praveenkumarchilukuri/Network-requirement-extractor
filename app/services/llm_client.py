import json
import re
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import httpx
from app.config import settings

SYSTEM_PROMPT = """You are an expert Network Systems Engineer and NLP Information Extraction agent.
Your task is to parse unstructured technical network specifications, RFCs, and SLAs into a strictly structured JSON schema.

Extracted JSON schema must follow:
{
  "specification_title": str,
  "document_category": str,
  "traffic_profile": {
    "traffic_class": "VOICE" | "VIDEO" | "MISSION_CRITICAL_DATA" | "BEST_EFFORT" | "STREAMING_MEDIA" | "NETWORK_CONTROL" | "BULK_TRANSFER" | "INTERACTIVE_GAMING" | "SENSING_TELEMETRY",
    "flow_direction": "UNIDIRECTIONAL" | "BIDIRECTIONAL" | "ASYMMETRIC",
    "priority": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL" | "EMERGENCY",
    "dscp": str or null,
    "cos_pcp": int (0-7) or null
  },
  "bandwidth": {
    "guaranteed_mbps": float or null,
    "peak_mbps": float or null,
    "burst_size_kb": float or null,
    "raw_text": str or null
  },
  "latency": {
    "max_one_way_latency_ms": float or null,
    "max_rtt_ms": float or null,
    "max_jitter_ms": float or null,
    "raw_text": str or null
  },
  "reliability": {
    "max_packet_loss_percent": float or null,
    "availability_percent": float or null,
    "mttr_minutes": float or null,
    "raw_text": str or null
  },
  "protocols": {
    "ip_version": "IPv4" | "IPv6" | "Dual-Stack",
    "transport_protocol": ["TCP" | "UDP" | "SCTP" | "ICMP" | "QUIC" | "ROCE_V2" | "ANY"],
    "application_protocol": str or null,
    "destination_ports": [int],
    "port_ranges": [str]
  },
  "security": {
    "encryption": "NONE" | "TLS 1.2" | "TLS 1.3" | "IPsec" | "MACsec" | "DTLS" | "WireGuard" | "Custom/Proprietary",
    "authentication_required": bool,
    "vpn_isolation": bool,
    "compliance_tags": [str]
  },
  "topology": {
    "source_zone": str or null,
    "destination_zone": str or null,
    "mtu_bytes": int or 1500,
    "redundancy": "NONE" | "Active-Standby" | "Active-Active" | "ECMP (Equal-Cost Multi-Path)" | "Dual-Homed" | "Ring Topology" | "N+1 Redundancy",
    "multicast": bool
  }
}
Return ONLY valid JSON matching this structure.
"""

class BaseLLMClient(ABC):
    @abstractmethod
    def extract_structured_requirements(self, text: str) -> Dict[str, Any]:
        pass

class MockLLMClient(BaseLLMClient):
    def extract_structured_requirements(self, text: str) -> Dict[str, Any]:
        from app.services.normalizer import UnitNormalizer
        t = text.lower()

        # Traffic Class detection
        traffic_class = "BEST_EFFORT"
        if any(w in t for w in ["voice", "sip", "voip", "g.711", "telephony"]):
            traffic_class = "VOICE"
        elif any(w in t for w in ["surgical", "4k video", "video stream", "rtsp", "webrtc", "telehealth video"]):
            traffic_class = "VIDEO"
        elif any(w in t for w in ["urllc", "trading", "financial", "scada", "hft", "critical data", "telematics", "rocev2", "robot control", "synchrophasor", "v2x", "collision avoidance"]):
            traffic_class = "MISSION_CRITICAL_DATA"
        elif any(w in t for w in ["sensor array", "smart factory sensor", "sensor cluster", "sensor telemetry"]):
            traffic_class = "SENSING_TELEMETRY"
        elif any(w in t for w in ["bgp routing", "ospf", "control plane"]):
            traffic_class = "NETWORK_CONTROL"
        elif any(w in t for w in ["backup", "bulk", "ftp", "replication"]):
            traffic_class = "BULK_TRANSFER"

        # Priority Tier
        priority = "MEDIUM"
        if any(w in t for w in ["critical", "mission-critical", "hft", "urllc", "emergency", "non-blocking", "safety messaging", "synchrophasor"]):
            priority = "CRITICAL"
        elif any(w in t for w in ["high priority", "platinum", "gold", "tier 1", "surgical", "feeder", "satellite", "carrier voice", "trunking"]):
            priority = "HIGH"
        elif any(w in t for w in ["low priority", "scavenger", "bronze"]):
            priority = "LOW"

        # DSCP Marking
        dscp = None
        if "ef" in t or "expedited forwarding" in t:
            dscp = "EF (Expedited Forwarding - 46)"
        elif "af41" in t or "cs4" in t:
            dscp = "AF41 (Low Drop - 34)"
        elif "af31" in t or "cs3" in t:
            dscp = "AF31 (Low Drop - 26)"
        elif "cs6" in t or "network control" in t:
            dscp = "CS6 (Network Control - 48)"

        # Bandwidth Parsing
        guaranteed_bw = None
        peak_bw = None
        
        peak_match = re.search(r'(?:peak|burst(?:\s*capacity|\s*peaks?|\s*rate)?)\s*(?:of|up\s*to|is|:)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:tbps|gbps|mbps|kbps|bps|gbit/s|mbit/s|gigabits?|megabits?))', text, re.I)
        if peak_match:
            peak_bw = UnitNormalizer.parse_bandwidth(peak_match.group(1))

        guar_match = re.search(r'(?:guaranteed|committed|dedicated|sustained|demands|bandwidth\s*of|throughput\s*of|uplink|feed(?:s)?)\s*(?:of|is|:)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:tbps|gbps|mbps|kbps|bps|gbit/s|mbit/s|gigabits?|megabits?))', text, re.I)
        if guar_match:
            guaranteed_bw = UnitNormalizer.parse_bandwidth(guar_match.group(1))

        if guaranteed_bw is None:
            bw_matches = re.findall(r'([0-9]+(?:\.[0-9]+)?\s*(?:tbps|gbps|mbps|kbps|bps|gbit/s|mbit/s|gigabits?|megabits?))', text, re.I)
            if bw_matches:
                vals = [UnitNormalizer.parse_bandwidth(m) for m in bw_matches if UnitNormalizer.parse_bandwidth(m)]
                if vals:
                    guaranteed_bw = vals[0]
                    if len(vals) > 1 and peak_bw is None:
                        peak_bw = max(vals)

        # Burst size
        burst_kb = None
        burst_match = re.search(r'burst(?:\s*size)?\s*(?:of|is|:)?\s*([0-9]+)\s*(?:kb|kbytes?|kilobytes?)', text, re.I)
        if burst_match:
            burst_kb = float(burst_match.group(1))

        # Latency Parsing
        one_way_lat = None
        rtt_lat = None
        jitter_ms = None

        # Flexible latency finder
        lat_candidates = re.findall(r'(?:(?:one-way|end-to-end|transit|propagation|fabric|collision\s*avoidance)?\s*(?:latency|delay|rtt))[^.,;]*?([0-9]+(?:\.[0-9]+)?\s*(?:ms|us|µs|s|milliseconds?|microseconds?))', text, re.I)
        if lat_candidates:
            one_way_lat = UnitNormalizer.parse_latency_or_jitter(lat_candidates[0])

        if one_way_lat is None:
            prenom_lat = re.search(r'([0-9]+(?:\.[0-9]+)?\s*(?:ms|us|µs|s|milliseconds?|microseconds?))\s+(?:one-way\s*)?(?:latency|delay|transit)', text, re.I)
            if prenom_lat:
                one_way_lat = UnitNormalizer.parse_latency_or_jitter(prenom_lat.group(1))

        # Flexible jitter finder
        jit_candidates = re.findall(r'(?:(?:packet\s*)?(?:jitter|delay\s*variation|pdv))[^.,;]*?([0-9]+(?:\.[0-9]+)?\s*(?:ms|us|µs|s|milliseconds?|microseconds?))', text, re.I)
        if jit_candidates:
            jitter_ms = UnitNormalizer.parse_latency_or_jitter(jit_candidates[0])
        else:
            prenom_jit = re.search(r'([0-9]+(?:\.[0-9]+)?\s*(?:ms|us|µs|s|milliseconds?|microseconds?))\s+(?:jitter|delay\s*variation)', text, re.I)
            if prenom_jit:
                jitter_ms = UnitNormalizer.parse_latency_or_jitter(prenom_jit.group(1))

        # Reliability
        loss_pct = UnitNormalizer.parse_loss(text)
        avail_pct = UnitNormalizer.parse_availability(text)

        # Protocols
        transports = []
        if "rocev2" in t or "roce" in t or "rdma" in t:
            transports.append("ROCE_V2")
        if "udp" in t:
            transports.append("UDP")
        if "quic" in t:
            transports.append("QUIC")
        if "tcp" in t and "roce" not in t:
            transports.append("TCP")
        if "sctp" in t:
            transports.append("SCTP")
        if not transports:
            transports = ["TCP"]

        app_proto = None
        if "grpc" in t:
            app_proto = "gRPC"
        elif "http/3" in t or "http3" in t:
            app_proto = "HTTP/3"
        elif "http/2" in t or "http2" in t:
            app_proto = "HTTP/2"
        elif "rtsp" in t:
            app_proto = "RTSP"
        elif "sip" in t:
            app_proto = "SIP"
        elif "mqtt" in t:
            app_proto = "MQTT"
        elif "coap" in t:
            app_proto = "CoAP"
        elif "bgp" in t:
            app_proto = "BGP"
        elif "modbus" in t:
            app_proto = "Modbus-TCP"
        elif "profinet" in t:
            app_proto = "PROFINET"

        # Ports
        ports = []
        port_matches = re.findall(r'(?:port|ports)\s*(?:is|are|:)?\s*([0-9]{2,5})', text, re.I)
        if port_matches:
            ports = [int(p) for p in port_matches]

        # Security
        enc = "NONE"
        if "tls 1.3" in t or "tls1.3" in t:
            enc = "TLS 1.3"
        elif "tls 1.2" in t or "tls1.2" in t:
            enc = "TLS 1.2"
        elif "ipsec" in t:
            enc = "IPsec"
        elif "macsec" in t:
            enc = "MACsec"
        elif "dtls" in t:
            enc = "DTLS"
        elif "wireguard" in t:
            enc = "WireGuard"

        auth = any(w in t for w in ["mutual auth", "mtls", "authenticate", "authentication required", "cert-based"])
        vpn = any(w in t for w in ["vpn", "vrf", "isolated", "directconnect", "private link", "dedicated vlan"])

        # Topology
        redundancy = "NONE"
        if any(w in t for w in ["active-standby", "standby link", "failover", "backup connectivity"]):
            redundancy = "Active-Standby"
        elif any(w in t for w in ["active-active", "dual active"]):
            redundancy = "Active-Active"
        elif any(w in t for w in ["ecmp", "equal-cost"]):
            redundancy = "ECMP (Equal-Cost Multi-Path)"
        elif any(w in t for w in ["dual-homed", "dual homed"]):
            redundancy = "Dual-Homed"
        elif any(w in t for w in ["ring"]):
            redundancy = "Ring Topology"

        mtu = UnitNormalizer.parse_mtu(text) or 1500

        return {
            "specification_title": "Parsed Technical Requirement",
            "document_category": "Technical Specification",
            "traffic_profile": {
                "traffic_class": traffic_class,
                "flow_direction": "BIDIRECTIONAL",
                "priority": priority,
                "dscp": dscp,
                "cos_pcp": None
            },
            "bandwidth": {
                "guaranteed_mbps": guaranteed_bw,
                "peak_mbps": peak_bw,
                "burst_size_kb": burst_kb,
                "raw_text": None
            },
            "latency": {
                "max_one_way_latency_ms": one_way_lat,
                "max_rtt_ms": rtt_lat,
                "max_jitter_ms": jitter_ms,
                "raw_text": None
            },
            "reliability": {
                "max_packet_loss_percent": loss_pct,
                "availability_percent": avail_pct,
                "mttr_minutes": None,
                "raw_text": None
            },
            "protocols": {
                "ip_version": "IPv6" if ("ipv6" in t and "ipv4" not in t) else ("Dual-Stack" if "dual-stack" in t else "IPv4"),
                "transport_protocol": transports,
                "application_protocol": app_proto,
                "destination_ports": ports,
                "port_ranges": []
            },
            "security": {
                "encryption": enc,
                "authentication_required": auth,
                "vpn_isolation": vpn,
                "compliance_tags": [tag for tag in ["HIPAA", "PCI-DSS", "FedRAMP", "3GPP", "IEEE 1588"] if tag.lower() in t]
            },
            "topology": {
                "source_zone": None,
                "destination_zone": None,
                "mtu_bytes": mtu,
                "redundancy": redundancy,
                "multicast": "multicast" in t
            }
        }

class OpenAILLMClient(BaseLLMClient):
    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1", model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model

    def extract_structured_requirements(self, text: str) -> Dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        user_prompt = "Extract network requirements from this text:\n\n" + text
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)

class GeminiLLMClient(BaseLLMClient):
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model

    def extract_structured_requirements(self, text: str) -> Dict[str, Any]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        full_text = SYSTEM_PROMPT + "\n\nTechnical Specification:\n" + text
        payload = {
            "contents": [
                {"parts": [{"text": full_text}]}
            ],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.1
            }
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(content)

def get_llm_client(provider: Optional[str] = None) -> BaseLLMClient:
    p = (provider or settings.DEFAULT_LLM_PROVIDER).lower()
    if p == "openai" and settings.OPENAI_API_KEY:
        return OpenAILLMClient(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)
    elif p == "gemini" and settings.GEMINI_API_KEY:
        return GeminiLLMClient(api_key=settings.GEMINI_API_KEY)
    return MockLLMClient()
