"""Persistent queue worker. Safe to stop; queued tasks remain in SQLite."""
import argparse, json, os, signal, time, traceback
from .runtime_store import RuntimeStore
from .orchestration import run_board_meeting

def run(root=None, poll_seconds=5, once=False):
    store = RuntimeStore(root)
    recovered = store.requeue_stale()
    store.event("Worker", "worker_started", f"Polling every {poll_seconds}s; recovered {recovered} stale task(s)")
    stopping = False
    def stop(*_):
        nonlocal stopping
        stopping = True
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not stopping:
        task = store.claim()
        if not task:
            if once:
                break
            time.sleep(poll_seconds)
            continue
        task_id = task["id"]
        try:
            payload = json.loads(task["payload"])
            store.event("CEO", "board_meeting_started", "Beginning market discovery", task_id)
            def log_agent(agent, phase, detail):
                store.event(agent, phase, detail, task_id)
            report = run_board_meeting(
                problem_space=payload.get("problem_space", "Find a profitable, underserved software product opportunity that can be built with near-zero starting capital."),
                region=payload.get("region", "India"),
                log_dir=str(store.root),
                event_callback=log_agent,
            )
            store.finish(task_id, report.get("log_file", ""))
        except Exception as exc:
            store.fail(task_id, traceback.format_exc())
        if once:
            break
    store.event("Worker", "worker_stopped", "Worker loop exited")
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default=os.getenv("STARTUP_HQ_DATA_DIR", "runs"))
    parser.add_argument("--poll-seconds", type=int, default=5)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    run(args.data_dir, args.poll_seconds, args.once)
