"""
RF Digital Forensics Toolkit - tinySA Interface  
Hardware abstraction layer for tinySA Ultra+ operations
"""

import serial
import time
import numpy as np
from typing import List, Tuple, Optional

class TinySAInterface:
    """Interface for tinySA Ultra+ spectrum analyzer"""
    
    def __init__(self, port: str = '/dev/cu.usbserial-*'):
        self.port = port
        self.serial_conn = None
        self.is_connected = False
        self.frequency_range = (0.1e6, 7.3e9)  # 100kHz to 7.3GHz
        
    def connect(self) -> bool:
        """Connect to tinySA Ultra+"""
        try:
            # Auto-detect tinySA port
            import glob
            ports = glob.glob('/dev/cu.usbserial-*')
            
            for port in ports:
                try:
                    self.serial_conn = serial.Serial(port, 115200, timeout=2)
                    time.sleep(0.1)
                    
                    # Send identification command
                    self.serial_conn.write(b'info\r\n')
                    response = self.serial_conn.readline().decode()
                    
                    if 'tinySA' in response.lower():
                        self.port = port
                        self.is_connected = True
                        print(f"✅ tinySA Ultra+ connected on {port}")
                        return True
                        
                except Exception:
                    if self.serial_conn:
                        self.serial_conn.close()
                    continue
                    
            print("❌ tinySA Ultra+ not found")
            return False
            
        except Exception as e:
            print(f"tinySA connection error: {e}")
            return False
    
    def sweep_spectrum(self, start_freq: float, stop_freq: float, 
                      points: int = 290) -> Tuple[np.ndarray, np.ndarray]:
        """
        Perform spectrum sweep
        
        Args:
            start_freq: Start frequency in Hz
            stop_freq: Stop frequency in Hz  
            points: Number of sweep points
            
        Returns:
            Tuple of (frequencies, power_levels) as numpy arrays
        """
        if not self.is_connected:
            print("tinySA not connected!")
            return None, None
            
        try:
            # Configure sweep
            cmd = f'sweep {int(start_freq)} {int(stop_freq)} {points}\r\n'
            self.serial_conn.write(cmd.encode())
            
            # Read sweep data
            frequencies = np.linspace(start_freq, stop_freq, points)
            power_levels = []
            
            for _ in range(points):
                response = self.serial_conn.readline().decode().strip()
                if response:
                    try:
                        power = float(response)
                        power_levels.append(power)
                    except ValueError:
                        power_levels.append(-100.0)  # Default for invalid data
                        
            return frequencies, np.array(power_levels)
            
        except Exception as e:
            print(f"Spectrum sweep error: {e}")
            return None, None
    
    def find_signals(self, start_freq: float, stop_freq: float,
                    threshold_db: float = -80.0) -> List[Tuple[float, float]]:
        """
        Find signals above threshold in frequency range
        
        Args:
            start_freq: Start frequency in Hz
            stop_freq: Stop frequency in Hz
            threshold_db: Minimum signal level in dBm
            
        Returns:
            List of (frequency, power) tuples for detected signals
        """
        frequencies, power_levels = self.sweep_spectrum(start_freq, stop_freq)
        
        if frequencies is None or power_levels is None:
            return []
            
        # Find peaks above threshold
        signals = []
        for freq, power in zip(frequencies, power_levels):
            if power > threshold_db:
                signals.append((freq, power))
                
        return signals
    
    def disconnect(self):
        """Disconnect from tinySA"""
        if self.serial_conn:
            self.serial_conn.close()
            self.is_connected = False
            print("tinySA Ultra+ disconnected")
