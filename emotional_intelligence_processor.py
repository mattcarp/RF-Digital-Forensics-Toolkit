#!/usr/bin/env python3
"""
Kenneth Emotional Intelligence Processor
Integrates OpenAI S2S for real-time emotional analysis of RF communications
"""

import asyncio
import json
import numpy as np
from datetime import datetime
import websockets
from openai import OpenAI
import os
import queue
import threading
import time

class EmotionalIntelligenceProcessor:
    def __init__(self):
        # Initialize OpenAI client
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
        # Emotional state tracking
        self.emotional_states = {
            'stress': 0.0,
            'panic': 0.0,
            'exhaustion': 0.0,
            'aggression': 0.0,
            'fear': 0.0,
            'confidence': 0.5
        }
        
        # Historical emotion data for trends
        self.emotion_history = []
        self.max_history = 100
        
        # Alert thresholds
        self.thresholds = {
            'stress': 0.7,
            'panic': 0.6,
            'exhaustion': 0.8,
            'aggression': 0.6,
            'fear': 0.7
        }
        
        # Audio processing
        self.audio_buffer = []
        self.buffer_duration = 5  # seconds
        self.sample_rate = 48000
        
        # Queues for processing
        self.audio_queue = queue.Queue(maxsize=50)
        self.emotion_queue = queue.Queue(maxsize=20)
        self.alert_queue = queue.Queue(maxsize=20)
        
        # Voice patterns database (Malta-specific)
        self.voice_patterns = {
            'distress_keywords': [
                'help', 'mayday', 'emergency', 'sinking', 'fire',
                'injured', 'medical', 'urgent', 'SOS', 'distress'
            ],
            'calm_indicators': [
                'roger', 'copy', 'acknowledged', 'proceeding', 
                'normal', 'routine', 'standing by'
            ]
        }
        
    async def analyze_audio_emotion(self, audio_data):
        """Analyze emotions from audio using OpenAI"""
        try:
            # Convert audio to suitable format
            if isinstance(audio_data, np.ndarray):
                # Normalize and convert to bytes
                audio_normalized = (audio_data * 32767).astype(np.int16)
                audio_bytes = audio_normalized.tobytes()
            else:
                audio_bytes = audio_data
            
            # Use OpenAI's audio analysis (when available)
            # For now, we'll use transcription + sentiment analysis
            
            # Transcribe audio
            transcript = await self.transcribe_audio(audio_bytes)
            
            if transcript:
                # Analyze emotional content
                emotions = await self.analyze_transcript_emotions(transcript)
                
                # Update emotional states
                self.update_emotional_states(emotions)
                
                # Check for alerts
                self.check_emotion_thresholds()
                
                return {
                    'transcript': transcript,
                    'emotions': emotions,
                    'timestamp': datetime.now().isoformat()
                }
            
            return None
            
        except Exception as e:
            print(f"Emotion analysis error: {e}")
            return None
    
    async def transcribe_audio(self, audio_bytes):
        """Transcribe audio using OpenAI Whisper"""
        try:
            # Create temporary audio file
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                # Write WAV header
                import wave
                with wave.open(tmp.name, 'wb') as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(self.sample_rate)
                    wav.writeframes(audio_bytes)
                
                # Transcribe
                with open(tmp.name, 'rb') as audio_file:
                    transcript = self.client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language="en"
                    )
                
                # Clean up
                os.unlink(tmp.name)
                
                return transcript.text
                
        except Exception as e:
            print(f"Transcription error: {e}")
            return None
    
    async def analyze_transcript_emotions(self, transcript):
        """Analyze emotions from transcript using GPT-4"""
        try:
            # Prepare prompt for emotional analysis
            prompt = f"""Analyze the following radio communication transcript for emotional indicators.
            Rate each emotion from 0.0 to 1.0:
            
            Transcript: "{transcript}"
            
            Provide ratings for:
            - Stress level
            - Panic level  
            - Exhaustion level
            - Aggression level
            - Fear level
            - Confidence level
            
            Also identify if this is an emergency communication.
            
            Return as JSON format:
            {{
                "stress": 0.0-1.0,
                "panic": 0.0-1.0,
                "exhaustion": 0.0-1.0,
                "aggression": 0.0-1.0,
                "fear": 0.0-1.0,
                "confidence": 0.0-1.0,
                "is_emergency": true/false,
                "key_indicators": ["list of emotional indicators found"]
            }}
            """
            
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert in analyzing emotional states from voice communications, particularly in maritime and aviation contexts."},
                    {"role": "user", "content": prompt}
                ],
                response_format={ "type": "json_object" }
            )
            
            emotions = json.loads(response.choices[0].message.content)
            return emotions
            
        except Exception as e:
            print(f"GPT-4 analysis error: {e}")
            # Fallback to rule-based analysis
            return self.fallback_emotion_analysis(transcript)
    
    def fallback_emotion_analysis(self, transcript):
        """Rule-based emotion analysis fallback"""
        transcript_lower = transcript.lower()
        
        # Check for distress keywords
        distress_count = sum(1 for word in self.voice_patterns['distress_keywords'] 
                           if word in transcript_lower)
        
        # Check for calm indicators
        calm_count = sum(1 for word in self.voice_patterns['calm_indicators'] 
                        if word in transcript_lower)
        
        # Calculate basic emotions
        stress = min(1.0, distress_count * 0.3)
        panic = min(1.0, distress_count * 0.4) if 'mayday' in transcript_lower else 0.2
        fear = min(1.0, distress_count * 0.25)
        confidence = max(0.1, 1.0 - stress) if calm_count > 0 else 0.3
        
        is_emergency = distress_count > 2 or 'mayday' in transcript_lower
        
        return {
            'stress': stress,
            'panic': panic,
            'exhaustion': 0.3,  # Can't determine from text alone
            'aggression': 0.1,  # Default low
            'fear': fear,
            'confidence': confidence,
            'is_emergency': is_emergency,
            'key_indicators': [word for word in self.voice_patterns['distress_keywords'] 
                             if word in transcript_lower]
        }
    
    def update_emotional_states(self, emotions):
        """Update tracked emotional states with smoothing"""
        # Apply exponential smoothing
        alpha = 0.3  # Smoothing factor
        
        for emotion, value in emotions.items():
            if emotion in self.emotional_states and isinstance(value, (int, float)):
                # Smooth the transition
                self.emotional_states[emotion] = (
                    alpha * value + (1 - alpha) * self.emotional_states[emotion]
                )
        
        # Add to history
        self.emotion_history.append({
            'timestamp': datetime.now().isoformat(),
            'states': self.emotional_states.copy(),
            'is_emergency': emotions.get('is_emergency', False)
        })
        
        # Trim history
        if len(self.emotion_history) > self.max_history:
            self.emotion_history = self.emotion_history[-self.max_history:]
    
    def check_emotion_thresholds(self):
        """Check if emotions exceed alert thresholds"""
        alerts = []
        
        for emotion, threshold in self.thresholds.items():
            if self.emotional_states.get(emotion, 0) > threshold:
                severity = self.calculate_severity(emotion, self.emotional_states[emotion])
                
                alert = {
                    'type': 'EMOTION_THRESHOLD',
                    'emotion': emotion.upper(),
                    'value': self.emotional_states[emotion],
                    'threshold': threshold,
                    'severity': severity,
                    'timestamp': datetime.now().isoformat()
                }
                
                alerts.append(alert)
                
                if not self.alert_queue.full():
                    self.alert_queue.put(alert)
                    print(f"🚨 {emotion.upper()} Alert: {self.emotional_states[emotion]:.2f} (threshold: {threshold})")
        
        return alerts
    
    def calculate_severity(self, emotion, value):
        """Calculate alert severity based on emotion type and value"""
        if emotion in ['panic', 'fear'] and value > 0.8:
            return 'CRITICAL'
        elif emotion == 'exhaustion' and value > 0.9:
            return 'CRITICAL'
        elif value > 0.85:
            return 'HIGH'
        elif value > 0.7:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def get_emotion_trends(self):
        """Analyze emotion trends over time"""
        if len(self.emotion_history) < 2:
            return None
        
        # Calculate trends for each emotion
        trends = {}
        
        for emotion in self.emotional_states.keys():
            recent_values = [h['states'][emotion] for h in self.emotion_history[-10:]]
            older_values = [h['states'][emotion] for h in self.emotion_history[-20:-10]]
            
            if older_values:
                recent_avg = np.mean(recent_values)
                older_avg = np.mean(older_values)
                
                trend = 'increasing' if recent_avg > older_avg + 0.1 else \
                       'decreasing' if recent_avg < older_avg - 0.1 else 'stable'
                
                trends[emotion] = {
                    'trend': trend,
                    'current': self.emotional_states[emotion],
                    'average': recent_avg,
                    'change': recent_avg - older_avg
                }
        
        return trends
    
    async def process_audio_stream(self, audio_data):
        """Process incoming audio stream"""
        # Add to buffer
        self.audio_buffer.extend(audio_data)
        
        # Process when buffer is full
        buffer_size = self.sample_rate * self.buffer_duration
        
        if len(self.audio_buffer) >= buffer_size:
            # Extract chunk for processing
            chunk = np.array(self.audio_buffer[:buffer_size])
            self.audio_buffer = self.audio_buffer[buffer_size:]
            
            # Analyze emotions
            result = await self.analyze_audio_emotion(chunk)
            
            if result and not self.emotion_queue.full():
                self.emotion_queue.put(result)
            
            return result
        
        return None


class EmotionWebSocketBridge:
    """Bridge emotions to WebSocket dashboard"""
    
    def __init__(self, processor):
        self.processor = processor
        self.ws_url = "ws://localhost:8000/ws"
        self.running = True
        
    async def stream_emotions(self):
        """Stream emotion data to dashboard"""
        try:
            async with websockets.connect(self.ws_url) as ws:
                print("✅ Connected to dashboard for emotion streaming")
                
                while self.running:
                    # Send emotion states
                    emotion_packet = {
                        'type': 'emotions',
                        'data': {
                            'states': self.processor.emotional_states,
                            'trends': self.processor.get_emotion_trends(),
                            'timestamp': datetime.now().isoformat()
                        }
                    }
                    await ws.send(json.dumps(emotion_packet))
                    
                    # Send emotion alerts
                    if not self.processor.alert_queue.empty():
                        alert = self.processor.alert_queue.get()
                        alert_packet = {
                            'type': 'emotion_alert',
                            'data': alert
                        }
                        await ws.send(json.dumps(alert_packet))
                    
                    # Send transcripts with emotions
                    if not self.processor.emotion_queue.empty():
                        result = self.processor.emotion_queue.get()
                        transcript_packet = {
                            'type': 'transcription',
                            'data': {
                                'text': result.get('transcript', ''),
                                'emotions': result.get('emotions', {}),
                                'timestamp': result.get('timestamp')
                            }
                        }
                        await ws.send(json.dumps(transcript_packet))
                    
                    await asyncio.sleep(0.5)
                    
        except Exception as e:
            print(f"Emotion streaming error: {e}")


async def main():
    """Main entry point"""
    print("=" * 60)
    print("🧠 Kenneth Emotional Intelligence System")
    print("🎯 Real-time emotion analysis for RF communications")
    print("=" * 60)
    
    # Check for OpenAI API key
    if not os.getenv('OPENAI_API_KEY'):
        print("⚠️  OPENAI_API_KEY not set. Using fallback emotion detection.")
        print("💡 Set your API key: export OPENAI_API_KEY='your-key-here'")
    
    # Initialize processor
    processor = EmotionalIntelligenceProcessor()
    
    # Initialize bridge
    bridge = EmotionWebSocketBridge(processor)
    
    # Start streaming
    await bridge.stream_emotions()


if __name__ == "__main__":
    asyncio.run(main())
