from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional


class AsyncJobQueue:
    """SDD v102.0: 轻量级异步后台任务引擎，避免大表对账、音频转写与19件套打包触发网关超时。"""

    def __init__(self, max_workers: int = 4) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="regpilot-job")
        self._lock = threading.Lock()
        self._jobs: Dict[str, Dict[str, Any]] = {}

    def submit(
        self,
        job_type: str,
        title: str,
        fn: Callable[[Callable[[int, str], None]], Any],
        actor: str = "desktop-user",
    ) -> Dict[str, Any]:
        job_id = f"JOB-{uuid.uuid4().hex[:8].upper()}"
        record: Dict[str, Any] = {
            "job_id": job_id,
            "job_type": job_type,
            "title": title,
            "actor": actor,
            "status": "QUEUED",
            "progress_pct": 0,
            "stage_message": "任务已进入异步队列",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "completed_at": None,
            "duration_ms": None,
            "result": None,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = record

        def _update_progress(pct: int, msg: str) -> None:
            with self._lock:
                self._jobs[job_id]["progress_pct"] = max(0, min(100, int(pct)))
                self._jobs[job_id]["stage_message"] = msg

        def _runner() -> None:
            t0 = time.perf_counter()
            with self._lock:
                self._jobs[job_id]["status"] = "RUNNING"
                self._jobs[job_id]["progress_pct"] = 10
                self._jobs[job_id]["stage_message"] = "正在后台执行..."
            try:
                res = fn(_update_progress)
                elapsed = int((time.perf_counter() - t0) * 1000)
                with self._lock:
                    self._jobs[job_id]["status"] = "COMPLETED"
                    self._jobs[job_id]["progress_pct"] = 100
                    self._jobs[job_id]["stage_message"] = "执行完成"
                    self._jobs[job_id]["completed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self._jobs[job_id]["duration_ms"] = elapsed
                    self._jobs[job_id]["result"] = res
            except Exception as exc:
                elapsed = int((time.perf_counter() - t0) * 1000)
                with self._lock:
                    self._jobs[job_id]["status"] = "FAILED"
                    self._jobs[job_id]["stage_message"] = f"执行失败: {exc}"
                    self._jobs[job_id]["completed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self._jobs[job_id]["duration_ms"] = elapsed
                    self._jobs[job_id]["error"] = str(exc)

        self._executor.submit(_runner)
        return dict(record)

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            j = self._jobs.get(job_id)
            return dict(j) if j else None

    def list_jobs(self, limit: int = 30) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._jobs.values())
        items.sort(key=lambda x: x["created_at"], reverse=True)
        return items[:limit]
