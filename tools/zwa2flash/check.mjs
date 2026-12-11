import { Driver, DriverMode } from "zwave-js";
const d = new Driver(process.argv[2], { testingHooks: { skipNodeInterview: true, loadConfiguration: false }, storage: { cacheDir: "./cache2" }, logConfig: { enabled: false } });
const t = setTimeout(() => { console.log("timeout; mode", DriverMode[d.mode]); process.exit(1); }, 40000);
d.once("error", (e) => { console.log("error", e.message.split("\n")[0]); process.exit(1); });
d.once("bootloader ready", async () => { console.log("still in bootloader, running app"); await d.leaveBootloader(); });
d.once("driver ready", async () => { const c = d.controller; console.log("mode", DriverMode[d.mode], "fw", c.firmwareVersion, "sdk", c.sdkVersion, "homeId", c.homeId?.toString(16), "nodes", c.nodes.size); clearTimeout(t); await d.destroy(); process.exit(0); });
await d.start();
