import { SerialPort } from "serialport";
const port = process.argv[2]; const wait = (ms) => new Promise((r) => setTimeout(r, ms));
async function cmd(c) {
  let sp;
  for (const [i, b] of [150, 300, 600].entries()) {
    if (sp) await new Promise((r) => sp.close(() => r()));
    if (i > 0) await wait(100);
    sp = new SerialPort({ path: port, baudRate: b, autoOpen: false });
    await new Promise((r, j) => sp.open((e) => (e ? j(e) : r())));
  }
  let buf = ""; sp.on("data", (d) => (buf += d.toString("latin1")));
  for (let i = 0; i < 20 && !buf.includes("cmd>"); i++) await wait(100);
  sp.write(c); await wait(300);
  await new Promise((r) => sp.close(() => r()));
  return buf;
}
async function listen(baud, send) {
  const s = new SerialPort({ path: port, baudRate: baud, autoOpen: false });
  await new Promise((r, j) => s.open((e) => (e ? j(e) : r())));
  let b2 = ""; s.on("data", (d) => (b2 += d.toString("latin1")));
  if (send) s.write(send);
  await wait(1200);
  await new Promise((r) => s.close(() => r()));
  return JSON.stringify(b2.slice(0, 200));
}
console.log("cmd:", JSON.stringify(await cmd(process.argv[3])));
for (const b of [115200, 230400, 460800, 921600]) console.log(b, await listen(b, "\r\n"));
