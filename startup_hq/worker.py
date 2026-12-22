"""Persistent queue worker for research, engineering drafts and customer discovery."""
import argparse, json, os, signal, time, traceback
from .runtime_store import RuntimeStore
from .orchestration import run_board_meeting
from .departments import build_spec_task, prospect_task, outreach_task
from .venture_execution import run_venture_cycle
from .github_publish import publish_approved_code
from .engineering_team import build_product_task


def run(root=None, poll_seconds=5, once=False):
    store=RuntimeStore(root)
    recovered=store.requeue_stale()
    store.event("Worker","worker_started",f"Polling every {poll_seconds}s; recovered {recovered} stale task(s)")
    stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
    while not stopping:
        task=store.claim()
        if not task:
            if once: break
            time.sleep(poll_seconds); continue
        task_id=task["id"]
        try:
            payload=json.loads(task["payload"])
            def emit(agent,phase,detail): store.event(agent,phase,detail,task_id)
            kind=task["kind"]
            if kind=="board_meeting":
                emit("CEO","board_meeting_started","Beginning market discovery")
                report=run_board_meeting(
                    problem_space=payload.get("problem_space","Find an underserved software product opportunity"),
                    region=payload.get("region","India"),log_dir=str(store.root),event_callback=emit)
                result=report.get("log_file","")
            elif kind=="venture_cycle":
                result_obj=run_venture_cycle(payload,store.root,emit)
                result_path=store.root/"ventures"/(task_id+".json")
                result_path.parent.mkdir(parents=True,exist_ok=True)
                result_path.write_text(json.dumps(result_obj,indent=2,ensure_ascii=False),encoding="utf-8")
                result=str(result_path)
            elif kind=="build_spec":
                result=build_spec_task(payload,store.root,emit)
                result_path=store.root/"engineering_drafts"/(task_id+".json")
                result_path.parent.mkdir(parents=True,exist_ok=True)
                result_path.write_text(json.dumps(result,indent=2),encoding="utf-8")
                result=str(result_path)
            elif kind=="prospect_research":
                result=prospect_task(payload,store.root,emit)
                result_path=store.root/"prospect_research"/(task_id+".json")
                result_path.parent.mkdir(parents=True,exist_ok=True)
                result_path.write_text(json.dumps(result,indent=2),encoding="utf-8")
                result=str(result_path)
            elif kind=="draft_outreach":
                result=outreach_task(payload,store.root,emit)
                result_path=store.root/"outreach_drafts"/(task_id+".json")
                result_path.parent.mkdir(parents=True,exist_ok=True)
                result_path.write_text(json.dumps(result,indent=2),encoding="utf-8")
                result=str(result_path)
            elif kind=="build_product":
                result_obj=build_product_task(payload,store.root,emit)
                result_path=store.root/"engineering_drafts"/(task_id+"_product.json")
                result_path.parent.mkdir(parents=True,exist_ok=True)
                result_path.write_text(json.dumps(result_obj,indent=2,ensure_ascii=False),encoding="utf-8")
                result=str(result_path)
            elif kind=="publish_code":
                result=publish_approved_code(payload,store.root,task_id,emit)
                result_path=store.root/"published_prs"/(task_id+".json")
                result_path.parent.mkdir(parents=True,exist_ok=True)
                result_path.write_text(json.dumps(result,indent=2),encoding="utf-8")
                result=str(result_path)
            else:
                raise ValueError("Unsupported task kind: "+kind)
            store.finish(task_id,str(result))
        except Exception:
            store.fail(task_id,traceback.format_exc())
        if once: break
    store.event("Worker","worker_stopped","Worker loop exited")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--data-dir",default=os.getenv("STARTUP_HQ_DATA_DIR","runs"))
    parser.add_argument("--poll-seconds",type=int,default=5)
    parser.add_argument("--once",action="store_true")
    args=parser.parse_args()
    run(args.data_dir,args.poll_seconds,args.once)
