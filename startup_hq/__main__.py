from .orchestration import run_board_meeting

if __name__ == "__main__":
    opportunity = input("Describe a customer problem or business opportunity: ").strip()
    if not opportunity:
        raise SystemExit("Please enter an opportunity.")
    report = run_board_meeting(opportunity)
    print("\n=== CEO DECISION ===\n", report["ceo_decision"])
    print("\n=== INDEPENDENT AUDIT ===\n", report["independent_audit"])
    print("\nSaved:", report["log_file"])
