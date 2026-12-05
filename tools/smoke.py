"""Assert the dashboard receives live ROS topic data from a running lab."""
import argparse
import json
import math
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["brake", "coast"])
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    args = parser.parse_args()
    expected = {"brake": 0.2, "coast": -0.5}[args.scenario]
    deadline = monotonic() + 20
    state = None
    while monotonic() < deadline:
        try:
            with urlopen(args.url + "/telemetry", timeout=1) as response:
                state = json.load(response)
        except (URLError, OSError):
            sleep(0.25)
            continue
        if state["pose"] and state["history"]:
            margin = state["history"][-1][1]
            if (state["pose"]["speed"] == 0
                    and math.isclose(margin, expected, abs_tol=0.001)
                    and bool(state["violation"]) == (args.scenario == "coast")):
                print(f"{args.scenario}: margin {margin:+.2f} m; violation={state['violation']}")
                return
        sleep(0.25)
    raise SystemExit(f"{args.scenario}: expected {expected:+.2f} m, latest telemetry: {state}")


if __name__ == "__main__":
    main()
