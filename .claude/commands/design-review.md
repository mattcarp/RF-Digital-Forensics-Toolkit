# Comprehensive Design Review with Fiona

Perform a world-class 8-phase design review following Silicon Valley standards.

## Execution Steps:

### 1. Initialize Design Review Environment
```bash
# Set up Playwright and prepare for screenshots
cd $PROJECT_ROOT
mkdir -p design-review-screenshots
```

### 2. Load MAC Design System References
- Read `~/Documents/projects/mc-design-system/tokens/mac-design-system.css`
- Read `~/Documents/projects/mc-design-system/docs/mac-design-principles.md`
- Parse design tokens and validation rules

### 3. Execute 8-Phase Design Review

#### Phase 0: Preparation
- Launch Playwright browser
- Set viewport to 1440x900 (desktop)
- Initialize console error tracking
- Set up performance monitoring

#### Phase 1: Interaction Testing
Test all interactive elements:
- Buttons (hover, active, disabled states)
- Forms (validation, error handling)
- Navigation (links, menus, breadcrumbs)
- Modals (open, close, escape key)
- Destructive actions (confirmations)

#### Phase 2: Responsiveness (Multi-Viewport)
Capture and analyze at:
- 375px (Mobile - iPhone 13 mini)
- 768px (Tablet - iPad portrait)
- 1440px (Desktop - MacBook Pro)
- 1920px (Wide - External monitor)

#### Phase 3: Visual Polish & MAC Compliance
Validate against MAC Design System:
- Color tokens (--mac-* variables)
- Typography (weights 100-400 only)
- Spacing (8px grid system)
- Component classes (.mac-*)
- Border radius standards
- Shadow and elevation

#### Phase 4: Accessibility (WCAG 2.1 AA)
- Keyboard navigation (Tab order)
- Focus indicators (visible, consistent)
- Color contrast (4.5:1 minimum)
- ARIA labels and roles
- Screen reader compatibility
- Skip links presence

#### Phase 5: Robustness
Test edge cases:
- Empty states design
- Loading states (skeletons)
- Error states (network failure)
- Content overflow (long text)
- Extreme data (0 items, 10000 items)

#### Phase 6: Code Health
Review implementation:
- Component reusability
- Design token usage
- CSS architecture
- Bundle size impact
- Performance metrics

#### Phase 7: Content & Console
- Grammar and spelling
- Console errors (none allowed)
- Console warnings (minimize)
- Network errors (404s, 500s)
- Performance warnings

#### Phase 8: Generate Report

### 4. Visual Scoring (1-10 Scale)

Calculate weighted scores:
```javascript
const scores = {
  visualHierarchy: score * 0.15,    // 15%
  colorContrast: score * 0.15,      // 15%
  typography: score * 0.10,          // 10%
  spacingLayout: score * 0.15,       // 15%
  interactiveElements: score * 0.10, // 10%
  visualConsistency: score * 0.10,   // 10%
  accessibility: score * 0.10,       // 10%
  performance: score * 0.05,         // 5%
  emotionalDesign: score * 0.05,     // 5%
  mobileResponsive: score * 0.05     // 5%
};
```

### 5. Issue Triage & Reporting

Format issues by priority:

```markdown
## Design Review Report - [Date]

### Overall Score: X.X/10

### Executive Summary
[2-3 sentences on overall design quality]

### What's Working Well ✅
- [Positive aspect 1]
- [Positive aspect 2]
- [Positive aspect 3]

### Critical Issues 🚨

#### [Blocker] Issue Title
- **Location**: page.tsx:45
- **Problem**: Description of the issue
- **Impact**: Why this matters
- **Fix**: `Add class="mac-button-primary" to button`
- **Screenshot**: [Evidence]

#### [High-Priority] Issue Title
- **Location**: Component.tsx:23
- **Problem**: Description
- **Fix**: Use `--mac-text-secondary` instead of hardcoded color

### Improvements 💡

#### [Medium-Priority] Suggestions
- Enhancement opportunities
- Performance optimizations

#### [Nitpick] Minor Polish
- Small aesthetic improvements

### MAC Design System Compliance
- Token Usage: XX%
- Component Reuse: XX%
- Accessibility: Pass/Fail
- Performance: XXms FCP, XXms TTI

### Specific Recommendations
1. **Immediate Actions** (Before merge):
   - Fix [specific issue]
   - Update [specific component]

2. **Follow-up Tasks** (Post-merge):
   - Optimize [area]
   - Enhance [feature]

### Screenshots
- 📱 Mobile: [Screenshots]
- 💻 Desktop: [Screenshots]
- ♿ Accessibility: [Test results]
```

### 6. Automated Execution

Run the automated design review:
```bash
node ~/Documents/projects/mc-design-system/tools/design-review-automation.js
```

### 7. Cross-Reference with Semgrep

Check for security issues in UI:
```bash
# Run Semgrep security scan
mcp__semgrep__security_check
```

## Design Review Checklist

### Visual Design ✨
- [ ] Uses only MAC color tokens
- [ ] Typography weights 100-400
- [ ] 8px spacing grid
- [ ] Consistent border radius
- [ ] Professional dark theme

### Interaction 🎯
- [ ] Hover states defined
- [ ] Focus states visible
- [ ] Active states feedback
- [ ] Disabled states clear
- [ ] Loading states smooth

### Responsiveness 📱
- [ ] Mobile (375px) optimized
- [ ] Tablet (768px) layout
- [ ] Desktop (1440px) perfect
- [ ] No horizontal scroll
- [ ] Touch targets 44x44px

### Accessibility ♿
- [ ] Keyboard navigable
- [ ] Screen reader friendly
- [ ] Color contrast WCAG AA
- [ ] Focus trap in modals
- [ ] Alt text on images

### Performance ⚡
- [ ] FCP < 1 second
- [ ] TTI < 2 seconds
- [ ] No layout shifts
- [ ] Images optimized
- [ ] Animations 60fps

### Code Quality 🏗️
- [ ] Components reusable
- [ ] No magic numbers
- [ ] CSS architecture clean
- [ ] TypeScript typed
- [ ] No console errors

## Success Criteria
- Overall Score ≥ 8.0/10
- Zero [Blocker] issues
- All [High-Priority] addressed
- WCAG AA compliance
- Zero console errors

---

*Design Review powered by Fiona & MAC Design System*
*Excellence is not optional - it's the standard*