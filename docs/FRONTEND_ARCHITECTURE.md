# Frontend Architecture

This document describes the architectural decisions for the AI Inbox Operations frontend application.

## Tech Stack
- **Framework**: Next.js (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS v4
- **API Communication**: Native `fetch` with strict TypeScript types

## Core Principles
1. **Action-Oriented Intelligence**: The UI is designed not to show volume (e.g. "12,000 emails"), but to show actionable tasks (e.g. "5 things need you").
2. **Trust & Transparency**: Every AI inference is distinctly separated from factual data. AI decisions can be audited via the Activity Log and corrected in the Review Queue.
3. **Safety & Progressive Disclosure**: Actions that modify the user's canonical mailbox (Gmail) are currently disabled. The UI reinforces the "Read-Only" state in the sidebar and Settings.

## Directory Structure
- `src/app`: Contains Next.js App Router pages.
  - `(app)`: A route group for authenticated pages that use the `Sidebar` layout.
  - `analysis`: The loading/progress screen during historical sync.
  - `/`: The root onboarding page.
- `src/components`:
  - `ui/`: Reusable, atomic design system components (Button, Card, Badge).
  - `layout/`: Structural components like the `Sidebar`.
- `src/lib`: Utilities and the `fetchApi` client.

## API Integration
The frontend acts as an intelligent control plane. It does not communicate with Gmail directly. Instead, it queries the FastAPI backend running on port 8000.
We use Next.js `rewrites` in `next.config.mjs` to proxy `/api/*` to `http://127.0.0.1:8000/*` to avoid CORS issues and keep client-side data fetching simple.
