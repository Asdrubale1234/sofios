// Prove del server con posta e limiti finti. Dalla radice: node server/assistenza/prova.mjs
import server from "./src/index.js";
let si = 0, tot = 0, spedite = [], persona = true, tutti = true, guasto = false;
const esito = (n, ok) => { tot++; si += ok ? 1 : 0; console.log(ok ? "OK    " : "ERRORE", n); };
const env = {
  PER_PERSONA: { limit: async () => ({ success: persona }) }, IN_TUTTO: { limit: async () => ({ success: tutti }) },
  POSTA: { send: async (m) => { if (guasto) throw new Error("x"); spedite.push(m); } },
};
const manda = async (corpo, altro = {}) => {
  const r = await server.fetch(new Request("https://aiuto.sofilabs.it/invia", {
    method: "POST", headers: { "content-type": "application/json" }, body: typeof corpo === "string" ? corpo : JSON.stringify(corpo), ...altro }), env);
  return [r.status, (await r.json()).errore];
};
const buono = { mail: "prova@example.com", testo: "La stampante non va", dati: "Versione: 1", errori: "12:00 cups: errore", foto: ["/9j/AAAA"] };
esito("messaggio buono: parte", (await manda(buono))[0] === 200 && spedite.length === 1);
const m = spedite[0];
esito("va ad assistenza@, si risponde a chi scrive", m.to === "assistenza@sofilabs.it" && m.replyTo === "prova@example.com");
esito("dentro: testo, dati, errori, foto", ["stampante", "Dati del computer", "Ultimi errori", "prova@example.com"].every((x) => m.text.includes(x)) && m.attachments.length === 1);
await manda({ ...buono, to: "altri@example.com" });
esito("non si puo' cambiare il destinatario", spedite.at(-1).to === "assistenza@sofilabs.it");
esito("mail sbagliata", (await manda({ ...buono, mail: "a@b" }))[1] === "mail");
esito("due indirizzi: no", (await manda({ ...buono, mail: "a@b.it,c@d.it" }))[1] === "mail");
esito("testo vuoto", (await manda({ ...buono, testo: "  " }))[1] === "vuoto");
esito("allegato che non e' una foto", (await manda({ ...buono, foto: ["TVqQAAMA"] }))[1] === "foto");
esito("troppe foto", (await manda({ ...buono, foto: Array(6).fill("/9j/AAAA") }))[1] === "foto");
esito("troppo grande", (await manda("x".repeat(4_000_001)))[0] === 413);
esito("non e' JSON", (await manda("ciao"))[0] === 400);
esito("JSON vuoto (null)", (await manda("null"))[0] === 400);
guasto = true; esito("posta guasta: lo dice", (await manda(buono))[1] === "invio"); guasto = false;
tutti = false; esito("limite generale", (await manda(buono))[0] === 429); tutti = true;
persona = false; esito("limite per persona", (await manda(buono))[0] === 429);
console.log(`RIEPILOGO: ${si} su ${tot}`); process.exit(si === tot ? 0 : 1);
