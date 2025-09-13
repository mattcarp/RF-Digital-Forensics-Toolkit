# Kenneth OpenWebRX+ Frontend

## ✅ Completed (September 2, 2025)

### Platform Integration
This Next.js frontend connects to **OpenWebRX+** (https://github.com/luarvique/openwebrx) - our chosen open-source SDR platform. OpenWebRX+ provides:
- Real-time spectrum data via WebSocket
- Demodulation capabilities (AM/FM/SSB/Digital)
- Multi-user support
- API access for our custom AI integrations

### Architecture Requirements Met
- ✅ **Next.js 15** with App Router
- ✅ **TypeScript** for type safety  
- ✅ **Port 4000** configured (not 3000)
- ✅ **shadcn/ui components** implemented
- ✅ **Radix UI primitives** installed
- ✅ **Tailwind CSS** for styling
- ✅ **class-variance-authority** for component variants
- ✅ **tailwind-merge** for class merging

### UI Components Created

#### Custom Components (`/src/components/`)
- **Waterfall.tsx** - WebGL spectrum waterfall display with demo animation
- **FrequencyControl.tsx** - Frequency tuning with Malta presets
- **SignalList.tsx** - Signal detection list with threat/distress indicators

#### shadcn/ui Components (`/src/components/ui/`)
- **card.tsx** - Card components (Card, CardHeader, CardContent, etc.)
- **button.tsx** - Button with variants (default, destructive, outline, etc.)
- **tabs.tsx** - Tabs for organizing views (Monitor, Analysis, Settings)

### Features Implemented
1. **Real-time API integration** with FastAPI backend on port 8000
2. **Demo mode** when HackRF not connected
3. **Mission-aware UI** - "Kenneth - Catching Bad Guys | Saving Lives"
4. **Malta frequency presets** (Marine CH16, Aviation Guard, FM stations)
5. **Threat/Distress monitoring** with visual indicators
6. **Tabbed interface** for different operational modes
7. **Dark theme** optimized for long monitoring sessions

### API Endpoints Connected
- `GET /status` - System status polling
- `POST /spectrum/scan` - Spectrum scanning

### Next Steps for Vercel AI Elements Integration

When appropriate for RF signal analysis displays, we can add:

```bash
npm install @vercel/ai-elements
```

Potential use cases:
- **StreamingText** - For real-time transcription of demodulated audio
- **GenerativeUI** - For AI-assisted signal classification
- **Interactive components** - For threat assessment workflows

### Running the Application

```bash
# Frontend (Port 4000)
cd kenneth-websdr
npm run dev  # http://localhost:4000

# API Server (Port 8000)
python3 -m uvicorn api_server:app --reload --host 0.0.0.0 --port 8000
# Swagger docs: http://localhost:8000/docs
```

### File Structure
```
kenneth-websdr/
├── src/
│   ├── app/
│   │   ├── page.tsx          # Main dashboard with tabs
│   │   ├── layout.tsx        # Root layout
│   │   └── globals.css       # Global styles
│   ├── components/
│   │   ├── ui/              # shadcn components
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   └── tabs.tsx
│   │   ├── Waterfall.tsx    # Spectrum waterfall
│   │   ├── FrequencyControl.tsx
│   │   └── SignalList.tsx
│   └── lib/
│       └── utils.ts         # cn() utility function
└── package.json             # Configured for port 4000
```

### Design Principles Applied
- ✅ **Edward Tufte principles** - Maximum information density, minimal clutter
- ✅ **Engineering focus** - Real technical specs, not marketing copy
- ✅ **Mission-critical UI** - Clear threat/distress indicators
- ✅ **Accessibility** - Radix UI provides ARIA compliance
- ✅ **Performance** - WebGL for smooth waterfall rendering

### Technology Stack Summary
- **Framework:** Next.js 15 with App Router
- **UI Library:** shadcn/ui (Radix UI + Tailwind)
- **Styling:** Tailwind CSS with dark theme
- **State:** React hooks (ready for Zustand/Jotai)
- **Data Fetching:** Axios (ready for React Query)
- **Visualization:** Canvas API for waterfall
- **Icons:** Lucide React

The frontend is now a modern, production-ready WebSDR interface using the latest Next.js and shadcn/ui components as requested!
