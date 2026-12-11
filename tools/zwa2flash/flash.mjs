// Reflash a Home Assistant Connect ZWA-2 to controller firmware, mirroring home-assistant/zwa2-toolbox.
// usage: node flash.mjs <port> probe|flash <file.gbl>
import fs from "node:fs";
import { SerialPort } from "serialport";
import { Driver, DriverMode } from "zwave-js";
import { BootloaderChunkType } from "@zwave-js/serial";
import { Bytes } from "@zwave-js/shared";
const [port, mode, file] = process.argv.slice(2);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

async function rtsDtrReset() {
  const sp = new SerialPort({ path: port, baudRate: 115200, autoOpen: false });
  await new Promise((r, j) => sp.open((e) => (e ? j(e) : r())));
  const set = (o) => new Promise((r, j) => sp.set(o, (e) => (e ? j(e) : r())));
  await set({ dtr: false, rts: true }); await wait(100);
  await set({ dtr: true, rts: false }); await wait(500);
  await set({ dtr: false, rts: false });
  await new Promise((r) => sp.close(() => r()));
  await wait(500);
}

async function commandModeReset() {
  let sp;
  for (const [i, b] of [150, 300, 600].entries()) {
    if (sp) await new Promise((r) => sp.close(() => r()));
    if (i > 0) await wait(100);
    sp = new SerialPort({ path: port, baudRate: b, autoOpen: false });
    await new Promise((r, j) => sp.open((e) => (e ? j(e) : r())));
  }
  const got = await new Promise((res) => {
    let buf = ""; const t = setTimeout(() => res(buf), 2000);
    sp.on("data", (d) => { buf += d.toString("latin1"); if (buf.includes("cmd>")) { clearTimeout(t); res(buf); } });
  });
  log("command mode reply:", JSON.stringify(got.slice(-60)));
  const ok = got.includes("cmd>");
  if (ok) { await new Promise((r) => sp.write("BZ", () => sp.drain(r))); log("sent BZ"); }
  await new Promise((r) => sp.close(() => r()));
  await wait(500);
  return ok;
}

async function startDriver() {
  const d = new Driver(port, {
    bootloaderMode: "stay",
    testingHooks: { skipNodeInterview: true, loadConfiguration: false },
    storage: { cacheDir: "./cache" },
    logConfig: { enabled: false },
  });
  const ready = new Promise((res, rej) => {
    d.once("driver ready", res); d.once("bootloader ready", res); d.once("cli ready", res);
    d.once("error", rej); setTimeout(() => rej(new Error("driver start timeout")), 30000);
  });
  try { await d.start(); await ready; }
  catch (e) { await d.destroy().catch(() => {}); await wait(500); throw e; }
  return d;
}

log("RTS/DTR reset into bootloader");
await rtsDtrReset();
let d;
try { d = await startDriver(); } catch (e) {
  log("driver failed after RTS/DTR:", e.message.split("\n")[0]);
  if (!(await commandModeReset())) { log("command mode not available"); process.exit(2); }
  try { d = await startDriver(); } catch (e2) { log("driver failed after BZ:", e2.message.split("\n")[0]); process.exit(2); }
}
log("mode:", DriverMode[d.mode]);
if (d.mode !== DriverMode.Bootloader) {
  try { await d.enterBootloader(); log("entered bootloader via firmware; mode:", DriverMode[d.mode]); }
  catch (e) { log("could not enter bootloader:", e.message); await d.destroy(); process.exit(3); }
}
if (mode === "probe") {
  log("bootloader options:", JSON.stringify(d.bootloader?.menu ?? null));
  await d.leaveBootloader(); log("left bootloader; mode:", DriverMode[d.mode]);
  await d.destroy(); process.exit(0);
}
const data = fs.readFileSync(file);
d.on("firmware update progress", (p) => process.stdout.write(`\r${p.progress ?? ""}%   `));
log("flashing", file, data.length, "bytes");
const r = await d.firmwareUpdateOTW(new Uint8Array(data));
console.log();
log("flash result:", JSON.stringify(r));
if (!r.success) { await d.destroy(); process.exit(4); }
// Erase NVM (switching from Zniffer to controller)
const opt = d.bootloader.findOption((o) => o === "erase nvm");
if (opt === undefined) { log("erase nvm option not found"); }
else {
  const sure = d.waitForBootloaderChunk((c) => c.type === BootloaderChunkType.Message && c.message.toLowerCase().includes("are you sure"), 1000);
  await d.bootloader.selectOption(opt); await sure;
  const done = d.waitForBootloaderChunk((c) => c.type === BootloaderChunkType.Message && c.message.toLowerCase().includes("erased"), 1000);
  await d.bootloader.writeSerial(Bytes.from("y", "ascii")); await done;
  log("NVM erased");
}
await d.leaveBootloader();
log("application started; mode:", DriverMode[d.mode]);
await d.destroy();
