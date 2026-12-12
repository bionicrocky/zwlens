"""Add-on entry point: read /data/options.json and start SeeWave on the ingress port."""
import json
import os
import sys

opts = {}
try:
    with open("/data/options.json") as f:
        opts = json.load(f)
except OSError:
    pass

args = [sys.executable, "-m", "seewave", "serve", "--no-browser", "--host", "0.0.0.0", "--port", "8377"]
source = opts.get("source", "zwave_js")
if source == "zwave_js" and opts.get("zwave_js_url"):
    args += ["--live", opts["zwave_js_url"]]
elif source == "zniffer" and opts.get("zniffer_device"):
    args += ["--zniffer", opts["zniffer_device"]]
    if opts.get("zniffer_region") is not None:
        args += ["--zniffer-frequency", str(opts["zniffer_region"])]
if opts.get("zwave_js_url"):
    os.environ["SEEWAVE_DEFAULT_LIVE"] = opts["zwave_js_url"]
print("starting:", " ".join(args[1:]), flush=True)
os.chdir("/app")
os.execv(sys.executable, args)
