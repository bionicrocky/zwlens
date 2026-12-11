import { SerialPort } from "serialport";
const port = process.argv[2]; const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let sp;
for (const [i, b] of [150, 300, 600].entries()) {
  if (sp) await new Promise((r) => sp.close(() => r()));
  if (i > 0) await wait(100);
  sp = new SerialPort({ path: port, baudRate: b, autoOpen: false });
  await new Promise((r, j) => sp.open((e) => (e ? j(e) : r())));
}
let buf = ""; sp.on("data", (d) => (buf += d.toString("latin1")));
await wait(1500); console.log("menu:", JSON.stringify(buf)); buf = "";
sp.write("?"); await wait(1500); console.log("help:", JSON.stringify(buf)); buf = "";
sp.write("BZ"); await wait(800); console.log("after BZ:", JSON.stringify(buf));
await new Promise((r) => sp.close(() => r()));
for (const baud of [115200]) {
  await wait(300);
  const s = new SerialPort({ path: port, baudRate: baud, autoOpen: false });
  await new Promise((r, j) => s.open((e) => (e ? j(e) : r())));
  let b2 = ""; s.on("data", (d) => (b2 += d.toString("latin1")));
  s.write("\r\n"); await wait(1500);
  console.log(baud, "reply:", JSON.stringify(b2.slice(0, 400)));
  await new Promise((r) => s.close(() => r()));
}
