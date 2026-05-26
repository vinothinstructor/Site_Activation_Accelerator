from __future__ import annotations

import asyncio
import copy
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.streaming.manager import ActivationContext


@dataclass
class Broadcaster:
    ctx: ActivationContext

    def broadcast_state_diff(self, prev: dict, new: dict) -> None:
        events = self._delta_to_events(prev, new)
        for event in events:
            self._enqueue(event)

    def _enqueue(self, event: dict) -> None:
        try:
            self.ctx.queue.put_nowait(event)
        except asyncio.QueueFull:
            try:
                self.ctx.queue.get_nowait()
                self.ctx.queue.put_nowait(event)
            except asyncio.QueueEmpty:
                pass

    def _delta_to_events(self, prev: dict, new: dict) -> list[dict]:
        events = []
        version = new["version"]

        # 1. Exceptions: new or status-changed
        prev_excs = {e.exception_id: e for e in prev.get("exceptions", [])}
        for new_exc in new.get("exceptions", []):
            prev_exc = prev_excs.get(new_exc.exception_id)
            if prev_exc is None:
                events.append({
                    "type": "exception_raised",
                    "version": version,
                    "exception": new_exc.model_dump(mode="json"),
                })
            elif prev_exc.status != new_exc.status:
                events.append({
                    "type": "exception_resolved",
                    "version": version,
                    "exception": new_exc.model_dump(mode="json"),
                })

        # 2. Agent statuses: any field changed
        result_field_map = {
            "site_selection": "site_selection",
            "feasibility":    "feasibility",
            "contract":       "contract",
            "budget":         "budget",
            "regulatory":     "regulatory",
            "irb":            "irb",
        }
        for agent_name, new_status in new.get("agent_statuses", {}).items():
            prev_status = prev.get("agent_statuses", {}).get(agent_name)
            if prev_status == new_status:
                continue

            result_field = result_field_map.get(agent_name)
            became_done = (
                result_field is not None
                and new_status.get("state") == "done"
                and prev.get(result_field) is None
                and new.get(result_field) is not None
            )

            if became_done:
                result_obj = new[result_field]
                events.append({
                    "type": "agent_completed",
                    "version": version,
                    "agent": agent_name,
                    "status": new_status,
                    "result": result_obj.model_dump(mode="json") if hasattr(result_obj, "model_dump") else result_obj,
                })
            else:
                events.append({
                    "type": "agent_status_changed",
                    "version": version,
                    "agent": agent_name,
                    "status": new_status,
                })

        # 3. KPIs changed
        if prev.get("kpis") != new.get("kpis"):
            events.append({
                "type": "kpis_updated",
                "version": version,
                "kpis": new["kpis"],
            })

        # 4. activation_completed — single-fire predicate
        if (not self.ctx.activation_completed_emitted
                and len(new.get("agent_statuses", {})) == 6
                and all(s.get("state") == "done" for s in new["agent_statuses"].values())):
            self.ctx.activation_completed_emitted = True
            events.append({
                "type": "activation_completed",
                "version": version,
                "final_state_summary": {
                    "total_duration_ms": self._compute_total_duration(new),
                    "total_exceptions": len(new.get("exceptions", [])),
                },
            })

        return events

    def _compute_total_duration(self, state: dict) -> int:
        started_ats = [s["started_at"] for s in state["agent_statuses"].values()
                       if s.get("started_at")]
        completed_ats = [s["completed_at"] for s in state["agent_statuses"].values()
                         if s.get("completed_at")]
        if not started_ats or not completed_ats:
            return 0
        earliest = min(datetime.fromisoformat(s.replace("Z", "+00:00")) for s in started_ats)
        latest = max(datetime.fromisoformat(s.replace("Z", "+00:00")) for s in completed_ats)
        return int((latest - earliest).total_seconds() * 1000)
