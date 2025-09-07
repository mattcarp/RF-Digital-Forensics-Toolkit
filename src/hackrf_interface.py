"""
RF Digital Forensics Toolkit - HackRF Interface
Hardware abstraction layer for HackRF One operations
"""

import subprocess
import numpy as np
from typing import Optional, Tuple
import time

class HackRFInterface:
    """Interface for HackRF One operations"""
    
    def __init__(self):
        self.device_info = None
        self.is_connected = False
        self._check_connection()
    
    def _check_connection(self) -> bool:
        """Check if HackRF is connected and responsive"""
        try:
            result = subprocess.run(['hackrf_info'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and "Found HackRF" in result.stdout:
                self.is_connected = True
                self._parse_device_info(result.stdout)
                return True
            return False
        except Exception as e:
            print(f"HackRF connection check failed: {e}")
            return False
    
    def _parse_device_info(self, info_output: str):
        """Parse hackrf_info output to extract device details"""
        lines = info_output.strip().split('\n')
        self.device_info = {}
        
        for line in lines:
            if "Serial number:" in line:
                self.device_info['serial'] = line.split(': ')[1]
            elif "Firmware Version:" in line:
                self.device_info['firmware'] = line.split(': ')[1]
            elif "Hardware Revision:" in line:
                self.device_info['revision'] = line.split(': ')[1]
    
    def capture_samples(self, frequency: float, sample_rate: int = 2000000, 
                       duration: float = 1.0) -> Optional[np.ndarray]:
        """
        Capture IQ samples from HackRF
        
        Args:
            frequency: Center frequency in Hz
            sample_rate: Sample rate in Hz (default 2MHz)
            duration: Capture duration in seconds
            
        Returns:
            Complex numpy array of IQ samples, or None if failed
        """
        if not self.is_connected:
            print("HackRF not connected!")
            return None
            
        num_samples = int(sample_rate * duration)
        
        try:
            # Use hackrf_transfer to capture samples
            cmd = [
                'hackrf_transfer',
                '-r', '/dev/stdout',
                '-f', str(int(frequency)),
                '-s', str(sample_rate),
                '-n', str(num_samples * 2)  # 2 bytes per sample (I+Q)
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=duration + 5)
            
            if result.returncode == 0:
                # Convert raw bytes to complex samples
                raw_data = np.frombuffer(result.stdout, dtype=np.int8)
                # Reshape and convert to complex
                iq_data = raw_data[::2] + 1j * raw_data[1::2]
                return iq_data.astype(np.complex64) / 128.0
            else:
                print(f"HackRF capture failed: {result.stderr.decode()}")
                return None
                
        except Exception as e:
            print(f"Sample capture error: {e}")
            return None
    
    def get_device_info(self) -> dict:
        """Get device information"""
        return self.device_info or {}
    
    def test_connection(self) -> bool:
        """Test HackRF connection"""
        print("Testing HackRF connection...")
        if self._check_connection():
            print(f"✅ HackRF connected: {self.device_info}")
            return True
        else:
            print("❌ HackRF not found or not responding")
            return False
