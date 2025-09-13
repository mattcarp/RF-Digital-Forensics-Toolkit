# Kenneth Documentation Index

## RF Digital Forensics Toolkit - Technical Documentation

### Core Documents

1. **[Kenneth WebSDR Implementation Guide](./kenneth-websdr-implementation.md)** 📡
   - Complete technical implementation bridging WebSDR forensics with Kenneth's mission
   - OpenWebRX+ configuration for Malta operations
   - Intelligent frequency hopping scanner
   - Next.js/shadcn frontend components
   - PostgreSQL forensics database schema
   - Full integration and launch scripts
   - Created: September 2, 2025

2. **[WebSDR Forensics Framework](./websdr-forensics-framework.md)** 📚
   - Comprehensive RF signal forensics implementation
   - HackRF One setup and configuration
   - Automated frequency hopping algorithms
   - Audio demodulation and transcription
   - Database architecture for forensic storage
   - KrakenSDR multi-channel expansion

3. **[Hardware Connection Guide](./hardware-connection.md)** 🔌
   - HackRF One connection procedures
   - PortaPack H2/H4 integration
   - USB mode vs PortaPack mode switching
   - Troubleshooting common issues

### Quick Reference

#### Mission
**KENNETH** - Dual Mission:
1. 🚨 **Catch Bad Guys** - Detect threats and malicious activity
2. 🆘 **Save Lives** - Find people in distress, beyond just emergency calls

#### Location
Victoria, Gozo, Malta 🇲🇹 - Mediterranean strategic monitoring position

#### Key Frequencies (Malta)
- **156.800 MHz** - Marine Channel 16 (Emergency)
- **121.500 MHz** - Aviation Emergency Guard
- **156.525 MHz** - DSC Channel 70 (Digital Distress)
- **103.700 MHz** - Magic Malta FM (Strongest in Gozo)
- **91.000 MHz** - Calypso Radio (Gozo Local)

#### Hardware
- HackRF One (Serial: ...2e2a5353)
- PortaPack H2/H4 with Mayhem firmware
- Scout 1m Marine VHF antenna
- Discone wideband antenna (25-1300 MHz)

### Getting Started

```bash
# 1. Review implementation guide
cat kenneth-websdr-implementation.md

# 2. Launch Kenneth system
cd /Users/matt/Documents/projects/RF-Digital-Forensics-Toolkit
./launch_kenneth.sh

# 3. Access interfaces
# WebSDR: http://localhost:8073
# Frontend: http://localhost:3000
# API: http://localhost:8000
```

### Architecture Overview

```
Kenneth System
├── OpenWebRX+ (WebSDR Interface)
├── Kenneth Scanner (Python - Mission-aware RF scanning)
├── Next.js Frontend (shadcn/ui components)
├── FastAPI Backend (Real-time alerts and analysis)
├── PostgreSQL/TimescaleDB (Forensic data storage)
├── Whisper (Multi-language transcription)
└── ElevenLabs (Audio noise reduction)
```

### Development Workflow

1. **RF Capture** → HackRF captures signals
2. **Mission Analysis** → Kenneth scanner assesses distress/threat levels
3. **Demodulation** → Extract audio from RF signals
4. **Enhancement** → ElevenLabs noise reduction
5. **Transcription** → Whisper multi-language processing
6. **Alert Generation** → Real-time notifications for critical detections
7. **Forensic Storage** → Chain of custody maintained for legal use

### ElevenLabs Voice Isolation Demo

The RF voice isolation pipeline uses ElevenLabs Audio Isolation to clean noisy RF audio before S2S analysis.

Prerequisites:

```bash
# Set your ElevenLabs API key in the environment (do not commit secrets)
export ELEVENLABS_API_KEY="<your_elevenlabs_key>"

# Optional: load from local env file if you store keys there
# set -a; source .env.local; set +a
```

Run the demo against sample audio in `audio_samples/`:

```bash
python3 rf_voice_isolation_pipeline.py
```

Expected outcome:

- Logs show duration sent and HTTP status code 200.
- Cleaned audio saved under `audio_samples/isolated_<name>.wav` and/or `cache/elevenlabs/`.
- Message includes: "Voice isolation successful".

---

*"If we can detect a Maltese fisherman in distress through static, we can detect anything."*

**Last Updated:** September 2, 2025
