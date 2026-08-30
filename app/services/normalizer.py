import re
from typing import Optional, Tuple

class UnitNormalizer:
    @staticmethod
    def parse_bandwidth(text: str) -> Optional[float]:
        """Normalize any bandwidth mention to float in Mbps."""
        if not text:
            return None
        text = text.lower().replace(",", "")
        
        # Patterns for Gbps / Gbit / Gb/s
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:gbps|gbit/s|gb/s|gigabits?(?:\s*per\s*sec(?:ond)?)?|g)', text)
        if match:
            return round(float(match.group(1)) * 1000.0, 3)
            
        # Patterns for Tbps / Tbit / Tb/s
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:tbps|tbit/s|tb/s|terabits?(?:\s*per\s*sec(?:ond)?)?|t)', text)
        if match:
            return round(float(match.group(1)) * 1000000.0, 3)
            
        # Patterns for Mbps / Mbit / Mb/s
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:mbps|mbit/s|mb/s|megabits?(?:\s*per\s*sec(?:ond)?)?|m)', text)
        if match:
            return round(float(match.group(1)), 3)
            
        # Patterns for Kbps / Kbit / Kb/s
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:kbps|kbit/s|kb/s|kilobits?(?:\s*per\s*sec(?:ond)?)?|k)', text)
        if match:
            return round(float(match.group(1)) / 1000.0, 3)
            
        # Patterns for bps / bits per second
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:bps|bits?\s*per\s*second)', text)
        if match:
            return round(float(match.group(1)) / 1000000.0, 3)
            
        return None

    @staticmethod
    def parse_latency_or_jitter(text: str) -> Optional[float]:
        """Normalize latency/jitter string to float in milliseconds (ms)."""
        if not text:
            return None
        text = text.lower().replace(",", "")
        
        # Patterns for microseconds (us, µs, microsecond)
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:us|µs|usec|microseconds?)', text)
        if match:
            return round(float(match.group(1)) / 1000.0, 4)
            
        # Patterns for seconds
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:s|sec|seconds?)(?!\s*per)', text)
        if match:
            # Check if this was accidentally matching ms/bps
            val = float(match.group(1))
            if val < 60.0: # assume reasonable latency in seconds
                return round(val * 1000.0, 3)
                
        # Patterns for milliseconds (ms, msec, milliseconds)
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:ms|msec|milliseconds?)', text)
        if match:
            return round(float(match.group(1)), 3)
            
        return None

    @staticmethod
    def parse_loss(text: str) -> Optional[float]:
        """Normalize packet loss expression to float percentage (e.g. 0.01 for 0.01%)."""
        if not text:
            return None
        text = text.lower()
        
        # Exponential representation like 10^-5 or 1e-4
        match = re.search(r'10\^\s*(-[0-9]+)|1e(-[0-9]+)', text)
        if match:
            exponent = int(match.group(1) or match.group(2))
            return round((10 ** exponent) * 100.0, 6)
            
        # Percentage like 0.001% or 0.001 percent
        match = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(?:%|percent)', text)
        if match:
            return round(float(match.group(1)), 4)
            
        return None

    @staticmethod
    def parse_availability(text: str) -> Optional[float]:
        """Normalize availability to float percentage (e.g. 99.999)."""
        if not text:
            return None
        text = text.lower()
        
        if "five nines" in text or "5 nines" in text:
            return 99.999
        if "six nines" in text or "6 nines" in text:
            return 99.9999
        if "four nines" in text or "4 nines" in text:
            return 99.99
        if "three nines" in text or "3 nines" in text:
            return 99.9
            
        match = re.search(r'(9[0-9](?:\.[0-9]+)?)\s*(?:%|percent)', text)
        if match:
            return round(float(match.group(1)), 4)
            
        return None

    @staticmethod
    def parse_mtu(text: str) -> Optional[int]:
        """Parse MTU size in bytes."""
        if not text:
            return None
        match = re.search(r'(?:mtu|packet\s*size|frame\s*size)\s*(?:of|is|:)?\s*([0-9]{3,5})', text, re.I)
        if match:
            return int(match.group(1))
        if "jumbo" in text.lower():
            return 9000
        return None
