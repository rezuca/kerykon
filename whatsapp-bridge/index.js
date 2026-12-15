const { default: makeWASocket, useMultiFileAuthState } = require("@whiskeysockets/baileys");
const qr = require("qrcode-terminal");
(async () => {
  const { state, saveCreds } = await useMultiFileAuthState("./auth");
  const sock = makeWASocket({ auth: state });
  sock.ev.on("creds.update", saveCreds);
  sock.ev.on("connection.update", u => { if (u.qr) qr.generate(u.qr, { small: true }); });
  sock.ev.on("messages.upsert", async ({ messages }) => {
    for (const m of messages) {
      const txt = m.message?.conversation || m.message?.extendedTextMessage?.text;
      if (!txt || m.key.fromMe) continue;
      const r = await fetch("http://127.0.0.1:18789/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt: txt, session: "wa-" + m.key.remoteJid }) });
      const j = await r.json();
      await sock.sendMessage(m.key.remoteJid, { text: j.reply || j.error || "(empty)" });
    }
  });
})();
