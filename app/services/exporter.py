import json
import yaml
from app.models.schemas import NetworkRequirementSpec

class RequirementExporter:
    @staticmethod
    def to_json(spec: NetworkRequirementSpec, indent: int = 2) -> str:
        return spec.model_dump_json(indent=indent)

    @staticmethod
    def to_yaml(spec: NetworkRequirementSpec) -> str:
        data = spec.model_dump()
        return yaml.dump(data, default_flow_style=False, sort_keys=False)

    @staticmethod
    def to_yang(spec: NetworkRequirementSpec) -> str:
        """
        Export requirement specification as an IETF-compliant YANG data instance
        (based on RFC 8345 / RFC 8542 Network Topology & Intent-Based Networking model).
        """
        transports = ", ".join([f'"{p.value}"' for p in spec.protocols.transport_protocol])
        ports = ", ".join(map(str, spec.protocols.destination_ports)) if spec.protocols.destination_ports else "none"
        
        yang_str = f"""module ietf-network-requirement-spec {{
  yang-version 1.1;
  namespace "urn:ietf:params:xml:ns:yang:ietf-network-requirement-spec";
  prefix nreq;

  organization "IETF Network Modeling Working Group";
  contact "ai-nlp-extractor@network-engineering.org";
  description
    "Extracted requirement specification for '{spec.specification_title}'.
     Document Category: {spec.document_category}";

  revision 2026-08-30 {{
    description "Auto-generated from unstructured technical specification.";
  }}

  container network-requirement-profile {{
    leaf specification-id {{
      type string;
      default "{spec.id or 'req-auto-001'}";
    }}

    container traffic-qos-profile {{
      leaf traffic-class {{
        type enumeration {{
          enum {spec.traffic_profile.traffic_class.value};
        }}
      }}
      leaf flow-direction {{
        type string;
        default "{spec.traffic_profile.flow_direction.value}";
      }}
      leaf priority-tier {{
        type string;
        default "{spec.traffic_profile.priority.value}";
      }}
      leaf dscp-marking {{
        type string;
        default "{spec.traffic_profile.dscp.value if spec.traffic_profile.dscp else 'none'}";
      }}
    }}

    container performance-sla {{
      container bandwidth {{
        leaf guaranteed-cir-mbps {{
          type decimal64 {{ fraction-digits 3; }}
          default "{spec.bandwidth.guaranteed_mbps if spec.bandwidth.guaranteed_mbps is not None else 0.0}";
        }}
        leaf peak-pir-mbps {{
          type decimal64 {{ fraction-digits 3; }}
          default "{spec.bandwidth.peak_mbps if spec.bandwidth.peak_mbps is not None else 0.0}";
        }}
      }}

      container latency-jitter {{
        leaf max-one-way-latency-ms {{
          type decimal64 {{ fraction-digits 3; }}
          default "{spec.latency.max_one_way_latency_ms if spec.latency.max_one_way_latency_ms is not None else 0.0}";
        }}
        leaf max-jitter-variation-ms {{
          type decimal64 {{ fraction-digits 3; }}
          default "{spec.latency.max_jitter_ms if spec.latency.max_jitter_ms is not None else 0.0}";
        }}
      }}

      container reliability {{
        leaf max-packet-loss-pct {{
          type decimal64 {{ fraction-digits 4; }}
          default "{spec.reliability.max_packet_loss_percent if spec.reliability.max_packet_loss_percent is not None else 0.0}";
        }}
        leaf availability-sla-pct {{
          type decimal64 {{ fraction-digits 4; }}
          default "{spec.reliability.availability_percent if spec.reliability.availability_percent is not None else 0.0}";
        }}
      }}
    }}

    container protocol-stack {{
      leaf ip-version {{
        type string;
        default "{spec.protocols.ip_version.value}";
      }}
      leaf-list transport-protocols {{
        type string;
        // [{transports}]
      }}
      leaf application-protocol {{
        type string;
        default "{spec.protocols.application_protocol.value if spec.protocols.application_protocol else 'unspecified'}";
      }}
      leaf destination-ports {{
        type string;
        default "{ports}";
      }}
    }}

    container security-topology {{
      leaf encryption-standard {{
        type string;
        default "{spec.security.encryption.value}";
      }}
      leaf redundancy-architecture {{
        type string;
        default "{spec.topology.redundancy.value}";
      }}
      leaf mtu-size-bytes {{
        type uint16;
        default {spec.topology.mtu_bytes or 1500};
      }}
    }}
  }}
}}
"""
        return yang_str
