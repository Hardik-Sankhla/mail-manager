# Phase 1A: Frontend Walkthrough

This document guides you through running and exploring the newly created AI Inbox Operations frontend.

## Getting Started

1. **Start the backend** (if not already running):
   ```bash
   uv run mail-assistant
   ```
   *The backend runs on `http://127.0.0.1:8000`.*

2. **Start the frontend**:
   Open a new terminal window, navigate to the `frontend` directory, and run:
   ```bash
   cd frontend
   npm run dev
   ```
   *The frontend runs on `http://localhost:3000`.*

## Exploring the Application

Navigate to `http://localhost:3000` in your browser.

### 1. Connection / Onboarding (`/`)
You will be greeted by the onboarding screen. It clearly outlines that the AI requires read access and explicitly states that it cannot modify your mailbox. 
- Clicking **Connect Gmail** will proxy a request to the backend's `/auth/gmail/start` endpoint, initiating the OAuth flow.

### 2. Initial Analysis (`/analysis`)
This screen represents the loading state while the historical sync takes place. 
- It actively polls the `/mailboxes/{id}/sync/status` endpoint.
- It displays the current phase and last page token processed, preventing fake percentage bars.
- Once complete, it redirects to the Overview.

### 3. Mailbox Overview (`/overview`)
The primary dashboard. It avoids showing raw metrics like "12,482 emails" and instead groups actionable intelligence into:
- **Needs You**: Action required by you (e.g., recruiter wait times).
- **Waiting**: Waiting on external responses.
- **Upcoming**: Time-sensitive events.
- **Review Queue Summary**: Items needing human confirmation.

### 4. Mailbox Audit (`/audit`)
A high-level view of what the AI discovered. It displays the total threads, active senders, and the AI's *proposed* semantic clusters (e.g., Work, Promotional, Financial) before any automation is enabled.

### 5. AI Organization Proposal (`/proposals`)
Deep dive into a specific cluster (e.g., "Promotional"). You can see representative examples and potential false positives, along with the AI's reasoning, before approving or rejecting the cluster.

### 6. Review Queue (`/review`)
The first-class review experience. For items with medium or low confidence, the AI explicitly states its Category, Intent, Importance, Actionability, and *Why* it made the decision. You can accept or correct it.

### 7. Thread Intelligence (`/thread/[id]`)
A detailed view of a single email thread. It separates the raw email facts (Timeline) from the AI's inferences (Summary, Recommended Action).

### 8. Activity / Audit Log (`/activity`)
A transparent log of all system and user events, including when syncs finish, when AI classifies items, and when users approve them.

### 9. Automation Policies (`/automation`)
A natural-language policy interface. It lists rules like "Auto-Archive Promotions" with explicit Risk Levels and Confidence Requirements.

### 10. Settings (`/settings`)
Shows connected accounts and explicit permissions. Destructive actions (like wiping the database) are visually separated in a "Danger Zone".

## Responsive Design
Resize your browser window. You'll notice the layout shifts from multi-column grids (`md:grid-cols-2`, `xl:grid-cols-3`) to stacked single-column layouts for mobile, ensuring the interface remains usable on all devices.
