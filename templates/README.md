# RF Demo Template Documentation

## Overview
A professional, reusable HTML template for demonstrating RF signal processing capabilities with before/after audio comparisons.

## Location
- **Template:** `/templates/demo_template.html`
- **Project Root:** `/Users/matt/Documents/projects/RF-Digital-Forensics-Toolkit/`

## Features
- ✨ Elegant, lightweight typography (Inter 200-600 weights)
- 📊 Configurable metrics dashboard
- 🎵 Three-stage audio processing pipeline
- 🎧 Side-by-side before/after comparison
- 📈 Animated spectrum visualizers
- 📱 Fully responsive design
- 🎨 Professional dark theme with cyan/green accents

## Quick Start

### 1. Copy the template
```bash
cp templates/demo_template.html my_demo.html
```

### 2. Edit the configuration
Open the file and modify the `DEMO_CONFIG` JavaScript object at the top:

```javascript
const DEMO_CONFIG = {
    // Page header
    title: "Your Demo Title",
    subtitle: "Your demo description",
    badge: "Live Demo",  // or "Test", "Beta", etc.
    
    // Metrics bar (4 metrics recommended)
    metrics: [
        { value: "25dB", label: "SNR Improvement" },
        { value: "1.8s", label: "Processing Time" },
        // Add your metrics...
    ],
    
    // Audio file paths
    audioFiles: {
        stage1: "path/to/raw.wav",
        stage2: "path/to/preprocessed.wav",
        stage3: "path/to/cleaned.wav"
    },
    
    // Technical details for each stage
    stage1: {
        title: "Raw Capture",
        details: {
            "Source": "Your source",
            "Hardware": "Your hardware",
            // Add your details...
        },
        qualityPercent: 25,  // 0-100
        qualityLabel: "Poor" // Poor/Moderate/Good/Excellent
    },
    // Configure stage2 and stage3...
}
```

### 3. Add your audio files
Place your audio files in the appropriate directories:
- `captures/` - Raw RF captures
- `processed/` - Preprocessed audio
- `cleaned/` - Final cleaned audio

### 4. Open in browser
```bash
open my_demo.html
```

## Configuration Options

### Badge Types
- `"Live Demo"` - For active demonstrations
- `"Test"` - For test builds
- `"Beta"` - For beta features
- `"Production"` - For production demos
- `"Malta"` - Location-specific badges
- Custom text as needed

### Quality Levels
The template automatically color-codes based on `qualityPercent`:
- 0-40%: Orange (Warning)
- 41-75%: Cyan (Primary)
- 76-100%: Green (Success)

### Stage Configuration
Each stage requires:
```javascript
{
    title: "Stage Name",
    details: {
        "Label": "Value",  // Key-value pairs for technical specs
    },
    qualityPercent: 50,    // Progress bar fill
    qualityLabel: "Good"   // Text label
}
```

### Results Section
Customize the final results with icons and metrics:
```javascript
results: [
    { icon: "📈", value: "25dB", label: "Improvement" },
    { icon: "🎯", value: "99%", label: "Accuracy" },
    // Add up to 4 results for best layout
]
```

## Customization

### Colors
Edit the CSS variables in the `:root` section:
```css
:root {
    --accent-primary: #00d4ff;  /* Cyan */
    --accent-success: #00ff88;  /* Green */
    --accent-warning: #ff6b35;  /* Orange */
}
```

### Typography
The template uses:
- **Headings:** Inter 200-400 weight (elegant, thin)
- **Body:** Inter 300-500 weight
- **Code:** JetBrains Mono 300-500 weight

### Responsive Breakpoints
- Desktop: 1400px max container
- Tablet: 768px (comparison grid stacks)
- Mobile: 640px (single column layout)

## Example Demos

### Maritime VHF Demo
```javascript
title: "Maritime VHF Signal Enhancement",
subtitle: "Channel 16 emergency frequency noise suppression from Malta harbor",
```

### Aviation Demo
```javascript
title: "Aviation Communications Clarity",
subtitle: "ATC communications enhancement with engine noise removal",
```

### FM Broadcast Demo
```javascript
title: "FM Broadcast Reception",
subtitle: "Weak signal enhancement from distant stations",
```

## Tips
1. Keep audio files under 10MB for fast loading
2. Use WAV for quality, MP3 for file size
3. Test on mobile devices for responsive design
4. Use relative paths for portability
5. Include at least 3 stages for best visual flow

## Browser Compatibility
- Chrome/Edge: Full support
- Firefox: Full support
- Safari: Full support (audio may need user interaction)
- Mobile: Fully responsive, touch-optimized

## License
Part of the RF Digital Forensics Toolkit
Malta SIGINT Operations 🇲🇹