"""End-to-End Orchestrator for Steps 1-9."""
import argparse
from src.steps1_5_pipeline import run as run_steps1_5
from src.step6_clustering import run_step6
from src.step7_fault_injection import run_step7
from src.step8_evaluation import run_step8
from src.step9_economics import run_step9


def main():
    parser = argparse.ArgumentParser(description="Run full 9-stage PV Fault Detection & Economics pipeline.")
    parser.add_argument("--config", default="config.json", help="Path to JSON/YAML configuration.")
    parser.add_argument("--skip-raw", action="store_true", help="Run only Step 9 economics without raw SCADA CSV.")
    parser.add_argument("--fit-scope", choices=["full", "dev"], default="full", help="Step 8 Isolation Forest fit scope.")
    args = parser.parse_args()

    if not args.skip_raw:
        run_steps1_5(args.config)
        run_step6(args.config)
        run_step7(args.config)
        run_step8(args.config, fit_scope=args.fit_scope)
    run_step9(args.config)


if __name__ == "__main__":
    main()
