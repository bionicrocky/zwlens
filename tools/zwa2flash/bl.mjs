import { SerialPort } from "serialport";
const port = process.argv[2]; const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const s = new SerialPort({ path: port, baudRate: 115200, autoOpen: false });
await new Promise((r, j) => s.open((e) => (e ? j(e) : r())));
let b = Buffer.alloc(0); s.on("data", (d) => (b = Buffer.concat([b, d])));
for (const w of ["\r", "\n", "\r\n", "3", "\x15", "\x06"]) { s.write(w); await wait(700); }
console.log("bytes:", b.length, JSON.stringify(b.toString("latin1").slice(0, 300)), b.subarray(0, 40).toString("hex"));
await new Promise((r) => s.close(() => r()));
