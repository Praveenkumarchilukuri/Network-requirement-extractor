from app.services.normalizer import UnitNormalizer

def test_bandwidth_normalization():
    assert UnitNormalizer.parse_bandwidth("10 Gbps") == 10000.0
    assert UnitNormalizer.parse_bandwidth("2.5 Gbit/s") == 2500.0
    assert UnitNormalizer.parse_bandwidth("500 Mbps") == 500.0
    assert UnitNormalizer.parse_bandwidth("100 Kbps") == 0.1
    assert UnitNormalizer.parse_bandwidth("1,000,000 bps") == 1.0
    assert UnitNormalizer.parse_bandwidth("1 Tbps") == 1000000.0

def test_latency_normalization():
    assert UnitNormalizer.parse_latency_or_jitter("20 ms") == 20.0
    assert UnitNormalizer.parse_latency_or_jitter("500 us") == 0.5
    assert UnitNormalizer.parse_latency_or_jitter("200 microseconds") == 0.2
    assert UnitNormalizer.parse_latency_or_jitter("0.05 seconds") == 50.0

def test_loss_and_availability_normalization():
    assert UnitNormalizer.parse_loss("0.01%") == 0.01
    assert UnitNormalizer.parse_loss("10^-5") == 0.001
    assert UnitNormalizer.parse_loss("1e-4") == 0.01
    assert UnitNormalizer.parse_availability("99.999%") == 99.999
    assert UnitNormalizer.parse_availability("five nines") == 99.999
    assert UnitNormalizer.parse_availability("99.95 percent") == 99.95

def test_mtu_normalization():
    assert UnitNormalizer.parse_mtu("MTU of 1500") == 1500
    assert UnitNormalizer.parse_mtu("jumbo frame support") == 9000
    assert UnitNormalizer.parse_mtu("packet size is 9000 bytes") == 9000
