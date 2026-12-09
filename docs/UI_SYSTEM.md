# UI System

The UI System for AI Inbox Operations is designed for a professional context. It minimizes cognitive load by avoiding flashy animations, heavy gradients, and arbitrary colors.

## Theming (Tailwind v4)

Our color palette is defined in `src/app/globals.css`.

### Core Colors
- **Background**: `#f8fafc` (Slate 50) - A very subtle, cool white.
- **Surface**: `#ffffff` (White) - Used for cards and interactive elements.
- **Primary**: `#2563eb` (Blue 600) - Understated, professional blue for primary actions.

### Risk Indicators
We use explicit colors to denote risk and confidence levels. The UI must never normalize destructive automation.
- **LOW**: `#059669` (Emerald) - Safe, informational, high-confidence.
- **MEDIUM**: `#d97706` (Amber) - Requires attention, medium-confidence, potentially ambiguous.
- **HIGH**: `#dc2626` (Red) - Destructive actions, warnings, critical requirements.
- **CRITICAL**: `#7f1d1d` (Dark Red) - System-level irreversible actions (e.g., wiping the database).

## Reusable Components

Located in `src/components/ui`:

1. **Button**: Supports variants like `primary`, `secondary`, `outline`, `danger`, and `ghost`.
2. **Badge**: Used to display status, confidence levels, and risk. Variants map directly to our risk indicators (`low`, `medium`, `high`).
3. **Card**: The primary container for information. Contains subcomponents (`CardHeader`, `CardTitle`, `CardDescription`, `CardContent`) to enforce a consistent internal layout and spacing.
4. **LoadingState**: A clean, centralized spinner for async operations.

## Accessibility (A11y)
- **Focus Rings**: All interactive elements (Buttons, Links) use `focus-visible:ring-2 focus-visible:ring-primary` for clear keyboard navigation.
- **Contrast**: The text (`#0f172a`) on background (`#f8fafc`) exceeds WCAG AA standards.
- **Semantic HTML**: We use `<aside>`, `<nav>`, `<main>`, `<time>`, and appropriate heading structures (`h1` through `h4`) to ensure screen readers can accurately parse the interface.
