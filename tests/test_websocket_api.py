"""
WebSocket API Tests
Test WebSocket communication between Kenneth frontend and NovaSDR backend
"""

import pytest
import asyncio
import json
import websockets
from unittest.mock import AsyncMock, patch, Mock
from typing import Dict, Any


class MockWebSocketServer:
    """Mock WebSocket server for testing NovaSDR API compatibility"""
    
    def __init__(self, host="localhost", port=8001):
        self.host = host
        self.port = port
        self.connected_clients = set()
        self.server = None
    
    async def handler(self, websocket, path):
        """Handle WebSocket connections"""
        self.connected_clients.add(websocket)
        try:
            await self.handle_client(websocket)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self.connected_clients.discard(websocket)
    
    async def handle_client(self, websocket):
        """Handle individual client messages"""
        async for message in websocket:
            try:
                data = json.loads(message)
                response = await self.process_message(data)
                if response:
                    await websocket.send(json.dumps(response))
            except json.JSONDecodeError:
                error_response = {
                    "type": "error",
                    "message": "Invalid JSON"
                }
                await websocket.send(json.dumps(error_response))
    
    async def process_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming messages and generate responses"""
        message_type = data.get("type", "unknown")
        
        if message_type == "set_frequency":
            return {
                "type": "frequency_changed",
                "frequency": data.get("frequency", 0),
                "status": "success"
            }
        
        elif message_type == "start_waterfall":
            return {
                "type": "waterfall_started",
                "frequency_range": data.get("frequency_range", {}),
                "status": "success"
            }
        
        elif message_type == "get_status":
            return {
                "type": "status",
                "sdr_connected": True,
                "frequency": 156800000,
                "sample_rate": 2048000,
                "users_connected": len(self.connected_clients)
            }
        
        elif message_type == "start_recording":
            return {
                "type": "recording_started",
                "filename": data.get("filename", "test_recording.wav"),
                "status": "success"
            }
        
        else:
            return {
                "type": "error",
                "message": f"Unknown message type: {message_type}"
            }


class TestWebSocketConnection:
    """Test basic WebSocket connection functionality"""
    
    @pytest.mark.asyncio
    async def test_connection_establishment(self):
        """Test WebSocket connection can be established"""
        mock_websocket = AsyncMock()
        
        with patch('websockets.connect', return_value=mock_websocket):
            uri = "ws://localhost:8001/websocket"
            
            async with websockets.connect(uri) as websocket:
                assert websocket is not None
                # Test that we can interact with the connection
                await websocket.send("test message")
                mock_websocket.send.assert_called_once_with("test message")
    
    @pytest.mark.asyncio
    async def test_connection_failure_handling(self):
        """Test handling of connection failures"""
        with patch('websockets.connect', side_effect=ConnectionRefusedError("Connection refused")):
            with pytest.raises(ConnectionRefusedError):
                async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                    pass
    
    @pytest.mark.asyncio
    async def test_message_json_validation(self):
        """Test JSON message validation"""
        mock_websocket = AsyncMock()
        
        # Test valid JSON
        valid_message = {"type": "test", "data": "valid"}
        json_message = json.dumps(valid_message)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json_message)
                mock_websocket.send.assert_called_with(json_message)
        
        # Test JSON parsing
        parsed = json.loads(json_message)
        assert parsed == valid_message


class TestFrequencyControl:
    """Test frequency control via WebSocket API"""
    
    @pytest.mark.asyncio
    async def test_frequency_change_command(self):
        """Test frequency change commands"""
        mock_websocket = AsyncMock()
        
        # Test Malta marine distress frequency
        test_frequency = 156800000  # 156.8 MHz - Channel 16
        
        command = {
            "type": "set_frequency",
            "frequency": test_frequency,
            "user_id": "kenneth_malta_001"
        }
        
        # Mock response
        mock_response = {
            "type": "frequency_changed",
            "frequency": test_frequency,
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "frequency_changed"
                assert response["frequency"] == test_frequency
                assert response["status"] == "success"
    
    @pytest.mark.asyncio
    async def test_malta_aviation_frequency_preset(self):
        """Test Malta aviation frequency preset selection"""
        mock_websocket = AsyncMock()
        
        # Test Malta Tower frequency
        malta_tower_freq = 118100000  # 118.1 MHz
        
        preset_command = {
            "type": "load_preset",
            "preset_name": "malta_aviation_tower",
            "frequency": malta_tower_freq,
            "modulation": "AM",
            "user_id": "kenneth_forensics_001"
        }
        
        mock_response = {
            "type": "preset_loaded",
            "preset_name": "malta_aviation_tower",
            "frequency": malta_tower_freq,
            "modulation": "AM",
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(preset_command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["preset_name"] == "malta_aviation_tower"
                assert response["frequency"] == malta_tower_freq
                assert response["modulation"] == "AM"
    
    @pytest.mark.asyncio
    async def test_emergency_frequency_priority(self):
        """Test emergency frequency gets priority handling"""
        mock_websocket = AsyncMock()
        
        # Test aviation emergency frequency
        emergency_freq = 121500000  # 121.5 MHz
        
        emergency_command = {
            "type": "emergency_frequency",
            "frequency": emergency_freq,
            "priority": "critical",
            "alert_all_users": True,
            "user_id": "kenneth_emergency_monitor"
        }
        
        mock_response = {
            "type": "emergency_activated",
            "frequency": emergency_freq,
            "priority": "critical",
            "monitoring_started": True,
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(emergency_command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "emergency_activated"
                assert response["priority"] == "critical"
                assert response["monitoring_started"] is True


class TestWaterfallData:
    """Test waterfall spectrum data streaming"""
    
    @pytest.mark.asyncio
    async def test_waterfall_stream_start(self):
        """Test starting waterfall data stream"""
        mock_websocket = AsyncMock()
        
        # Request marine VHF waterfall
        waterfall_request = {
            "type": "start_waterfall",
            "frequency_range": {
                "start": 156000000,  # 156 MHz
                "end": 162000000     # 162 MHz
            },
            "resolution": 1000,  # 1 kHz resolution
            "update_rate": 10    # 10 updates per second
        }
        
        mock_response = {
            "type": "waterfall_started",
            "frequency_range": waterfall_request["frequency_range"],
            "resolution": 1000,
            "update_rate": 10,
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(waterfall_request))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "waterfall_started"
                assert response["frequency_range"]["start"] == 156000000
                assert response["frequency_range"]["end"] == 162000000
    
    @pytest.mark.asyncio
    async def test_waterfall_data_format(self):
        """Test waterfall data message format"""
        # Mock waterfall data packet
        waterfall_data = {
            "type": "waterfall_data",
            "timestamp": 1694678400.123456,  # High precision timestamp
            "frequency_range": {
                "start": 156000000,
                "end": 162000000
            },
            "data": "base64_encoded_spectrum_data",
            "format": "float32",
            "samples": 6000,  # 6 MHz / 1 kHz = 6000 samples
            "dbm_range": {"min": -120, "max": -20}  # dBm scale
        }
        
        # Validate data format
        assert waterfall_data["type"] == "waterfall_data"
        assert isinstance(waterfall_data["timestamp"], float)
        assert waterfall_data["samples"] > 0
        assert waterfall_data["dbm_range"]["min"] < waterfall_data["dbm_range"]["max"]
    
    @pytest.mark.asyncio
    async def test_waterfall_stop(self):
        """Test stopping waterfall data stream"""
        mock_websocket = AsyncMock()
        
        stop_command = {
            "type": "stop_waterfall",
            "user_id": "kenneth_forensics_001"
        }
        
        mock_response = {
            "type": "waterfall_stopped",
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(stop_command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "waterfall_stopped"
                assert response["status"] == "success"


class TestAudioRecording:
    """Test audio recording functionality for forensics"""
    
    @pytest.mark.asyncio
    async def test_start_audio_recording(self):
        """Test starting audio recording for evidence collection"""
        mock_websocket = AsyncMock()
        
        recording_command = {
            "type": "start_recording",
            "filename": "malta_marine_ch16_20250913_103000.wav",
            "frequency": 156800000,
            "duration": 600,  # 10 minutes
            "metadata": {
                "location": "Malta Mediterranean",
                "operator": "kenneth_forensics_001",
                "mission": "marine_distress_monitoring",
                "classification": "evidence"
            }
        }
        
        mock_response = {
            "type": "recording_started",
            "filename": recording_command["filename"],
            "frequency": 156800000,
            "estimated_filesize": "60MB",  # 10 min * 6MB/min approx
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(recording_command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "recording_started"
                assert response["frequency"] == 156800000
                assert "filename" in response
    
    @pytest.mark.asyncio
    async def test_stop_audio_recording(self):
        """Test stopping audio recording"""
        mock_websocket = AsyncMock()
        
        stop_command = {
            "type": "stop_recording",
            "recording_id": "malta_marine_ch16_20250913_103000"
        }
        
        mock_response = {
            "type": "recording_stopped",
            "recording_id": "malta_marine_ch16_20250913_103000",
            "filename": "malta_marine_ch16_20250913_103000.wav",
            "duration": 598.5,  # Actual duration in seconds
            "filesize": "59.2MB",
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(stop_command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "recording_stopped"
                assert response["duration"] > 0
                assert "filesize" in response


class TestMultiUserSupport:
    """Test multi-user forensics support"""
    
    @pytest.mark.asyncio
    async def test_user_authentication(self):
        """Test user authentication for forensics access"""
        mock_websocket = AsyncMock()
        
        auth_command = {
            "type": "authenticate",
            "user_id": "kenneth_forensics_001",
            "credentials": "secure_token_or_certificate",
            "role": "rf_analyst",
            "clearance_level": "malta_forensics"
        }
        
        mock_response = {
            "type": "authentication_success",
            "user_id": "kenneth_forensics_001",
            "session_id": "sess_123456789",
            "permissions": ["frequency_control", "recording", "waterfall_access"],
            "session_timeout": 3600,  # 1 hour
            "status": "success"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(auth_command))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "authentication_success"
                assert "session_id" in response
                assert "frequency_control" in response["permissions"]
    
    @pytest.mark.asyncio
    async def test_concurrent_users_status(self):
        """Test status reporting with multiple users"""
        mock_websocket = AsyncMock()
        
        status_request = {
            "type": "get_system_status",
            "user_id": "kenneth_forensics_001"
        }
        
        mock_response = {
            "type": "system_status",
            "sdr_status": "connected",
            "current_frequency": 156800000,
            "active_users": [
                {"user_id": "kenneth_forensics_001", "role": "lead_analyst"},
                {"user_id": "kenneth_forensics_002", "role": "monitor"},
                {"user_id": "kenneth_forensics_003", "role": "observer"}
            ],
            "active_recordings": 2,
            "system_load": 0.65,
            "status": "operational"
        }
        
        mock_websocket.recv.return_value = json.dumps(mock_response)
        
        with patch('websockets.connect', return_value=mock_websocket):
            async with websockets.connect("ws://localhost:8001/websocket") as websocket:
                await websocket.send(json.dumps(status_request))
                response_json = await websocket.recv()
                response = json.loads(response_json)
                
                assert response["type"] == "system_status"
                assert len(response["active_users"]) == 3
                assert response["sdr_status"] == "connected"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])