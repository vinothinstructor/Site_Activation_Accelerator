# Solution 1 Demo Script

**Duration target:** 4–5 minutes
**Audience:** Hackathon judges (clinical operations + technical evaluators)

---

## Setup (before demo starts)

- Backend running on port 8001
- Frontend running on port 5174 (or current Vite port)
- Browser tab pre-opened to landing page (`http://localhost:5174`)
- DevTools closed
- Window maximized
- No other tabs visible

---

## Demo arc (with timing)

### Beat 1 — The problem (0:00 – 0:30) — 30 seconds

**Stay on landing page. Narrate over the hero section.**

> "Today, activating clinical trial sites for a Phase III oncology trial takes 6 to 9 months. Site selection alone takes weeks. Contract negotiation, country by country, takes more. Regulatory submissions sequential. Every delay pushes the trial start date back.
>
> What if six AI agents could do that work in parallel — and only pause when human judgment is genuinely required?"

---

### Beat 2 — Start the activation (0:30 – 0:50) — 20 seconds

**Click "Load demo protocol" → confirm protocol fills in.**

> "This is a typical Phase III NSCLC protocol with PD-L1 ≥50% inclusion, 14 sites across six countries. Standard scope."

**Verify Japan is checked.** Click "Start Activation."

> "And we're off."

---

### Beat 3 — Watch the agents work (0:50 – 2:00) — 70 seconds

**Stay on dashboard. Point to elements as you narrate.**

> "Site Selection runs first. Watch the streaming reasoning [point to the typewriter text] — the agent is querying the Avacare network of 1,100 sites, filtering by therapeutic area, scoring by historical enrollment performance."

**When Site Selection completes:**

> "14 sites ranked across 6 countries. Now four agents fan out in parallel — Feasibility, Contract, Budget, Regulatory."

**As agents work, point out:**

> "Each agent streams its reasoning. Feasibility is assessing the portfolio's eligibility yield. Budget is computing per-site costs against GrantPlan benchmarks. Regulatory is building country-specific checklists."

---

### Beat 4 — The exception (2:00 – 3:00) — 60 seconds

**When Contract reaches blocked state:**

> "Now the supervisor pauses. The Contract Agent detected three Japan sites requiring CTA deviations outside the standard Avacare template. Japanese Clinical Trial Act Article 20 requires specific subject injury compensation language. The agent could approve and apply — or could ask for human judgment. It correctly chose to ask."

**Click the exception card.**

> "Here's the diff. Three major deviations, side-by-side with the master CTA template. The operator can approve as-is, modify specific clauses, or reject and escalate to legal."

**Optional: click "Show master CTA reference" to show the sync-scroll panel.**

> "The full master CTA is here for reference — both panels scroll in lockstep."

**Optional: click "Modify" → edit one clause → submit.**

> "Each clause is independently editable. The operator's edits are captured in the audit trail and applied to the affected sites. Let's approve in this case."

**Click Approve.**

---

### Beat 5 — Resume and completion (3:00 – 3:45) — 45 seconds

**Watch agents finish.**

> "Contract resumes. IRB starts now that the four parallel agents have finished. Localized ICFs in six languages. KPIs update in real time — sites activated, days saved, cost vs CRO baseline."

**When completion modal appears:**

> "Done. 14 sites activated. $1.61 million saved versus CRO baseline. 142 days faster than the sequential approach. Every deliverable — site profiles, redlined CTAs, budgets, regulatory checklists, ICFs — captured with audit trail."

---

### Beat 6 — The output (3:45 – 4:30) — 45 seconds

**Close modal. Click on Site Selection row.**

> "Each agent's full output is inspectable. Site Selection's ranking with reasoning per site. PI experience. Avacare network membership. Why this site over that one."

**Close. Click on Budget.**

> "Budget breakdown per site, with variance from benchmark median. The savings come from Avacare network rate advantages and consolidated procedure pricing."

**Close. Click on Contract.**

> "And the contract result shows exactly what happened. 11 sites with the AI-proposed redlines applied. 3 sites flagged for legal review per the operator's earlier decision. Complete audit trail."

---

### Beat 7 — Close (4:30 – 5:00) — 30 seconds

> "Six agents. Under human supervision. From protocol to activated sites in weeks instead of months. That's $250 million in annual revenue impact for IQVIA — and 142 days back in every trial's calendar.
>
> Solution 2 — the Protocol Co-Pilot — and Solution 3 — the AI Analytics chatbot — are also in scope for this hackathon, but this is the one that ships the biggest dollar impact today."

**Pause. Wait for questions.**

---

## Failure mode handling

### If the backend hangs mid-demo
1. Stay calm. The mock data is deterministic — this shouldn't happen.
2. If it does: open a second tab, navigate to the dashboard URL. The activation continues running.
3. Worst case: refresh and restart. Use the backup video (see below).

### If streaming text doesn't type out
- Skip the "watch the streaming reasoning" line in Beat 3.
- Pivot to: "The agents work in parallel — see the four agent rows updating simultaneously."

### If the exception doesn't fire
- The activation is configured with JP selected, which triggers the Japan exception reliably. Verify JP is checked before starting.
- If exception still doesn't fire: navigate back to landing, start over with JP selected.

### If the completion modal doesn't appear
- The modal fires when all 6 agents reach done. If one is stuck, manually scroll to verify all six show DONE.
- If a modal regression bug appears, narrate over the static dashboard: "And here's the final state — every agent done, KPIs locked in."

### Network connectivity loss
- If you're presenting via Zoom/screen-share and connection drops: have the backup video ready (see below).

---

## Backup video

Before demo day, record a flawless 5-minute walkthrough as a backup:

1. Tools: macOS QuickTime (Cmd+Shift+5 for screen recording) or OBS
2. Practice the script 3 times before recording
3. Record at 1920×1080, 30fps minimum
4. Include cursor movement and mouse clicks (visible cursor highlighting if possible)
5. No system notifications or other apps visible
6. Save as `solution1_demo_backup.mp4` in the repo root
7. Test playback before demo day

**Use the backup if:**
- Live demo breaks mid-presentation
- You have <2 minutes to spare and need to fast-forward
- Network issues prevent live screen-share
