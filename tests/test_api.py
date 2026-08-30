from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"

def test_samples_endpoint():
    res = client.get("/api/v1/samples")
    assert res.status_code == 200
    samples = res.json()
    assert len(samples) >= 10
    assert "title" in samples[0]

def test_extract_endpoint():
    payload = {
        "text": "5G URLLC slice demands 100 Mbps throughput, 1 ms latency, 0.2 ms jitter, 99.999% availability with TLS 1.3 over UDP.",
        "method": "hybrid"
    }
    res = client.post("/api/v1/extract", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["bandwidth"]["guaranteed_mbps"] == 100.0
    assert data["latency"]["max_one_way_latency_ms"] == 1.0
    assert data["security"]["encryption"] == "TLS 1.3"
    assert data["validation"]["is_valid"] is True

def test_evaluate_endpoint_post():
    res = client.post("/api/v1/evaluate?method=hybrid")
    assert res.status_code == 200
    report = res.json()
    assert report["total_samples"] >= 10
    assert report["schema_compliance_rate"] == 1.0
    assert report["overall_f1"] > 0.85

def test_evaluate_endpoint_get():
    res = client.get("/api/v1/evaluate?method=hybrid")
    assert res.status_code == 200
    report = res.json()
    assert report["total_samples"] >= 10
    assert report["schema_compliance_rate"] == 1.0
    assert report["overall_f1"] > 0.85

def test_export_yang_endpoint():
    extract_res = client.post("/api/v1/extract", json={
        "text": "Voice SIP trunking with 150 Mbps, EF marking, and Active-Standby redundancy.",
        "method": "hybrid"
    })
    spec = extract_res.json()
    
    export_res = client.post("/api/v1/export", json={
        "spec": spec,
        "format": "yang"
    })
    assert export_res.status_code == 200
    assert "module ietf-network-requirement-spec" in export_res.text
