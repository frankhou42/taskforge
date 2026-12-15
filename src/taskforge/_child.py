"""Sandbox child: runs one candidate's code on a list of inputs.

Run as `python -s -P _child.py` with PYTHONHASHSEED=0. Reads a pickled request from stdin:
    {"code": str, "entry": str, "calls": [args_tuple, ...], "timeout": float,
     "max_timeouts": int}  # after this many timeouts, skip the rest as timeouts
and writes a pickled list of results to stdout, one per call:
    ("ok", output, args_after_call)   args_after_call shows input mutation
    ("error", "ExcType: message")
    ("timeout",)

Only the standard library is used. This is a
process boundary for timeouts and crashes, not a security sandbox: it runs
hand-written candidates, not untrusted code.
"""
import copy
import io
import pickle
import signal
import sys


class _Timeout(BaseException):  # BaseException so `except Exception` can't eat it
    pass


def _on_alarm(signum, frame):
    raise _Timeout()


def _safe(value):
    """Return value if it pickles, else its repr tagged as unpicklable."""
    try:
        pickle.dumps(value)
        return value
    except Exception:
        return ("<unpicklable>", repr(value))


def main():
    req = pickle.load(sys.stdin.buffer)
    out = sys.stdout.buffer
    sys.stdout = io.StringIO()  # swallow candidate prints
    sys.setrecursionlimit(10_000)
    signal.signal(signal.SIGALRM, _on_alarm)

    results = []
    ns = {"__name__": "candidate"}
    try:
        exec(compile(req["code"], "<candidate>", "exec"), ns)
        fn = ns[req["entry"]]
    except BaseException as e:  # noqa: BLE001 - report any load failure
        msg = f"load failed: {type(e).__name__}: {e}"
        results = [("error", msg)] * len(req["calls"])
        pickle.dump(results, out)
        return

    timeouts = 0
    for args in req["calls"]:
        if timeouts >= req["max_timeouts"]:
            results.append(("timeout",))
            continue
        call_args = copy.deepcopy(args)
        signal.setitimer(signal.ITIMER_REAL, req["timeout"])
        try:
            value = fn(*call_args)
            signal.setitimer(signal.ITIMER_REAL, 0)
            results.append(("ok", _safe(value), _safe(call_args)))
        except _Timeout:
            timeouts += 1
            results.append(("timeout",))
        except RecursionError as e:
            signal.setitimer(signal.ITIMER_REAL, 0)
            results.append(("error", f"RecursionError: {e}"))
        except BaseException as e:  # noqa: BLE001
            signal.setitimer(signal.ITIMER_REAL, 0)
            results.append(("error", f"{type(e).__name__}: {e}"))
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    pickle.dump(results, out)


if __name__ == "__main__":
    main()
