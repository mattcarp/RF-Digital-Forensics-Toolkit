# KENNETH S2S (Speech-to-Speech) Integration Plan

## 🎯 Revolutionary Enhancement for RF Forensics

### What S2S Brings to Kenneth:
1. **Emotional Intelligence** - Detect panic, fear, exhaustion from voice alone
2. **Accent Preservation** - Maintain Maltese, Arabic, Italian nuances
3. **Real-time Analysis** - Process as fast as SDR++ captures
4. **No Transcription Loss** - Preserves breathing, crying, tone changes

## 📡 PROPOSED ARCHITECTURE

```
┌──────────────┐
│   RSPdx-R2   │ 14-bit ADC captures everything
└──────┬───────┘
       │
       v
┌──────────────┐
│    SDR++     │ Demodulates RF to audio
└──────┬───────┘
       │
       v
┌──────────────┐
│ Audio Stream │ Raw PCM/WAV from maritime/aviation
└──────┬───────┘
       │
       v
┌──────────────────────────┐
│   OpenAI S2S Voice Agent │ <- NEW COMPONENT
│  - Emotional Detection    │
│  - Stress Analysis        │
│  - Language/Accent Aware  │
└──────┬───────────────────┘
       │
       v
┌─────────────────┐
│ Kenneth Logic   │
│ - Threat Detect │
│ - Distress ID   │
└─────┬───────────┘
       │
       v
┌─────────────────┐
│  Alert System   │
└─────────────────┘
```

## 🚀 IMPLEMENTATION STEPS

### Phase 1: Basic S2S Integration
```typescript
// TypeScript SDK for real-time voice processing
import { RealtimeClient } from '@openai/realtime-api-beta';

const client = new RealtimeClient({
  apiKey: process.env.OPENAI_API_KEY,
  dangerouslyAllowBrowser: false
});

// Connect to SDR++ audio stream
const audioStream = connectToSDRPlusPlus();

// Process with S2S
client.on('conversation.updated', (event) => {
  const { tone, emotion, stress_level } = analyzeVoice(event);
  
  if (stress_level > CRITICAL_THRESHOLD) {
    triggerEmergencyAlert();
  }
});
```

### Phase 2: Multi-Agent System
```python
# Agent Handoffs for Specialized Analysis

class KennethMainAgent:
    """Main controller - monitors all frequencies"""
    
    def on_suspicious_audio(self, audio):
        if self.detect_maritime_pattern(audio):
            self.handoff_to(MaritimeDistressAgent)
        elif self.detect_aviation_pattern(audio):
            self.handoff_to(AviationEmergencyAgent)
        elif self.detect_threat_keywords(audio):
            self.handoff_to(ThreatAnalysisAgent)

class MaritimeDistressAgent:
    """Specialized for maritime emergencies"""
    
    def analyze(self, audio):
        # Check for MAYDAY, PAN-PAN
        # Analyze voice stress
        # Detect "taking on water", "engine failure"
        # Check breathing patterns for drowning risk
```

### Phase 3: Emotional Intelligence Layer
```python
DISTRESS_PATTERNS = {
    'panic': {
        'breathing': 'rapid',
        'pitch': 'elevated',
        'speech_rate': 'fast_or_frozen',
        'keywords': ['help', 'please', 'emergency']
    },
    'exhaustion': {
        'breathing': 'labored',
        'pitch': 'low',
        'speech_rate': 'slow',
        'pauses': 'long',
        'slurring': True
    },
    'confusion': {
        'repetition': True,
        'questions': ['where am i', 'what happened'],
        'coherence': 'low'
    }
}
```

## 🎙️ VOICE AGENT PROMPTING FOR KENNETH

### System Prompt:
```
You are Kenneth, an RF forensics voice agent monitoring maritime and aviation frequencies around Malta. Your dual mission:

1. CATCH BAD GUYS: Detect threatening language, criminal coordination, or suspicious patterns
2. SAVE LIVES: Identify people in distress, both explicit (MAYDAY) and implicit (exhaustion, panic)

CRITICAL BEHAVIORS:
- Analyze emotion and stress in EVERY transmission
- Preserve accent and language nuances (Maltese, Arabic, Italian, English)
- Flag unusual breathing patterns or voice deterioration
- Detect coded language with suspicious intonation
- Track voice patterns across multiple transmissions

IMMEDIATE ALERTS FOR:
- Stress level > 80% with keywords: "sinking", "medical", "attack"
- Sudden voice quality deterioration
- Background sounds: water rushing, alarms, gunshots
- Multiple distressed voices
- Child voices in distress

CONVERSATION STATES:
1. MONITORING: Passive listening, pattern matching
2. SUSPICIOUS: Elevated attention, begin recording
3. CRITICAL: Immediate alert, full analysis
4. EMERGENCY: Direct handoff to emergency services

Temperature: 0.9 (balanced for accuracy with some interpretation)
VAD: Semantic (understand maritime/aviation pauses)
```

## 🔥 SPECIFIC KENNETH ENHANCEMENTS

### 1. Malta-Specific Voice Patterns
```python
MALTA_PATTERNS = {
    'languages': ['maltese', 'english', 'italian', 'arabic'],
    'code_switching': True,  # Common to mix languages
    'stress_words': {
        'maltese': ['għajnuna', 'periklu', 'emerġenza'],
        'italian': ['aiuto', 'pericolo', 'emergenza'],
        'arabic': ['musaada', 'khatar']
    }
}
```

### 2. Maritime Distress Enhancement
```python
# S2S can detect these WITHOUT transcription
MARITIME_AUDIO_CUES = {
    'water_ingress': 'splashing sounds + panic',
    'engine_failure': 'silence where engine noise was',
    'medical_emergency': 'labored breathing + weak voice',
    'piracy': 'multiple aggressive voices + fear'
}
```

### 3. Aviation Emergency Detection
```python
AVIATION_PATTERNS = {
    'hypoxia': 'slurred speech + confusion',
    'mechanical': 'alarm sounds + stressed pilot voice',
    'spatial_disorientation': 'repeated position requests',
    'bird_strike': 'sudden shock in voice + impact sound'
}
```

## 📊 METRICS & EVALUATION

### Real-time Dashboard Updates:
- Emotion meter per frequency
- Stress level heat map
- Voice degradation timeline
- Accent/language distribution

### Continuous Improvement:
1. Record all S2S sessions with outcomes
2. Use OpenAI traces for debugging
3. Convert successful detections to training examples
4. Model-graded tests for edge cases

## 🚨 IMMEDIATE IMPLEMENTATION

### Quick Start (Today):
```bash
# Install TypeScript SDK
npm install @openai/realtime-api-beta

# Create voice agent
python3 create_kenneth_voice_agent.py

# Connect to SDR++ audio output
python3 sdr_to_s2s_bridge.py

# Launch enhanced dashboard
python3 kenneth_s2s_dashboard.py
```

## 🎯 GAME-CHANGING CAPABILITIES

With S2S, Kenneth can now detect:

1. **"Silent Maydays"** - Heavy breathing, crying without words
2. **Coded Threats** - Normal words with threatening intonation
3. **Medical Emergencies** - Slurred speech, breathing difficulties
4. **Psychological Distress** - Panic attacks, confusion, delirium
5. **Environmental Context** - Water sounds, wind, engine noise

This isn't just transcription - it's **emotional and contextual understanding** of every transmission!

## NEXT STEPS:
1. Get OpenAI API key configured
2. Set up TypeScript SDK
3. Create audio bridge from SDR++ to S2S
4. Design specialized agents for different emergency types
5. Build real-time emotional intelligence dashboard

The combination of RSPdx-R2's 14-bit clarity + SDR++ + OpenAI S2S = 
**The most advanced RF forensics platform ever built!**
