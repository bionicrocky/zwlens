import { Zniffer } from "zwave-js";
import { SerialPort } from "serialport";
const port = process.argv[2]; const wait = (ms) => new Promise((r) => setTimeout(r, ms));
// bridge version
let sp;
for (const [i, b] of [150, 300, 600].entries()) {
  if (sp) await new Promise((r) => sp.close(() => r()));
  if (i > 0) await wait(100);
  sp = new SerialPort({ path: port, baudRate: b, autoOpen: false });
  await new Promise((r, j) => sp.open((e) => (e ? j(e) : r())));
}
let buf = ""; sp.on("data", (d) => (buf += d.toString("latin1")));
await wait(500); sp.write(process.argv[3] || "I"); await wait(800);
console.log("bridge:", JSON.stringify(buf));
await new Promise((r) => sp.close(() => r()));
await wait(300);
const z = new Zniffer(port, { logConfig: { enabled: false } });
z.on("error", (e) => console.log("zniffer error", e.message));
try {
  await Promise.race([z.init(), wait(15000).then(() => { throw new Error("init timeout"); })]);
  console.log("ZNIFFER firmware detected. chip:", z.chipType, "ok");
} catch (e) { console.log("zniffer init failed:", e.message); }
await z.destroy().catch(() => {});
