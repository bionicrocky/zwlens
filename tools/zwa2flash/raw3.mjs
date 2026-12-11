import { SerialPort } from "serialport";
const port = process.argv[2]; const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let sp;
for (const [i, b] of [150, 300, 600].entries()) {
  if (sp) await new Promise((r) => sp.close(() => r()));
  if (i > 0) await wait(100);
  sp = new SerialPort({ path: port, baudRate: b, autoOpen: false });
  await new Promise((r, j) => sp.open((e) => (e ? j(e) : r())));
}
let chunks = []; const t0 = Date.now();
sp.on("data", (d) => chunks.push([Date.now() - t0, d.toString("latin1")]));
for (let i = 0; i < 20 && !chunks.map(c=>c[1]).join("").includes("cmd>"); i++) await wait(100);
sp.write("BZ");
await new Promise((r) => sp.drain(r));
await new Promise((r) => sp.update({ baudRate: 115200 }, r));
await wait(1500);
sp.write("\n"); await wait(1500);
await new Promise((r) => sp.close(() => r()));
for (const [t, s] of chunks.slice(0, 15)) console.log(t, JSON.stringify(s.slice(0, 120)));
console.log("total chunks", chunks.length);
