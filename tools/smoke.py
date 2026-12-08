"""Check the ROS-to-dashboard path and optionally record its live telemetry."""
import argparse
import json
from pathlib import Path
from time import monotonic, sleep
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["brake", "coast"])
    parser.add_argument("--backend", choices=["python", "gazebo"], default="python")
    parser.add_argument("--minimum-clearance", type=float, default=0.5)
    parser.add_argument("--brake-delay", type=float, default=0.0)
    parser.add_argument("--expect-violation", choices=["yes", "no"])
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--trace", type=Path)
    args = parser.parse_args()

    final_x = {"brake": 2.1, "coast": 2.6 if args.backend == "gazebo" else 2.8}
    expected_x = final_x[args.scenario] + 0.5 * args.brake_delay
    expected = 2.8 - args.minimum_clearance - expected_x
    expect_violation = expected < 0 if args.expect_violation is None else args.expect_violation == "yes"
    # The Gazebo model can overshoot and rebound after velocity is set to zero.
    tolerance = 0.10 if args.backend == "gazebo" else 0.001
    deadline = monotonic() + 40
    state = None
    samples = []
    while monotonic() < deadline:
        try:
            with urlopen(args.url + "/telemetry", timeout=1) as response:
                state = json.load(response)
        except OSError:
            sleep(0.10)
            continue
        if state["pose"] and state["history"]:
            elapsed, margin = state["history"][-1]
            samples.append({"time": elapsed, "margin": margin, **state["pose"]})
            if (abs(state["pose"]["speed"]) < 0.02
                    and abs(margin - expected) < tolerance
                    and abs(state["minimum_margin"] - expected) < tolerance
                    and (state["minimum_margin"] < 0) == expect_violation
                    and (state["first_violation_seconds"] is not None) == expect_violation
                    and bool(state["violation"]) == expect_violation):
                print(json.dumps({
                    "backend": args.backend,
                    "scenario": args.scenario,
                    "clearance": args.minimum_clearance,
                    "brake_delay": args.brake_delay,
                    "minimum_margin": state["minimum_margin"],
                    "first_violation_seconds": state["first_violation_seconds"],
                    "warning": state["violation"],
                }))
                if args.trace:
                    args.trace.write_text(json.dumps({
                        "scenario": args.scenario, "samples": samples,
                        "clearance": args.minimum_clearance,
                    }))
                return
        sleep(0.10)
    detail = {k: v for k, v in (state or {}).items() if k != "history"}
    raise SystemExit(f"{args.scenario}: expected {expected:+.2f} m, telemetry: {detail}")


if __name__ == "__main__":
    main()
