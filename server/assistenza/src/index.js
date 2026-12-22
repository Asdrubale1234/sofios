// Riceve un messaggio di assistenza e lo spedisce per mail. Non salva e non scrive nei registri nulla.
const A = "assistenza@sofilabs.it", DA = "app@invio.sofilabs.it";
const MASSIMO = 4_000_000, FOTO = 5;

const risposta = (stato, errore) => Response.json(errore ? { ok: false, errore } : { ok: true }, { status: stato });
const testo = (v, lungo) => (typeof v === "string" ? v.trim().slice(0, lungo) : "");

// legge al massimo MASSIMO byte, anche se chi scrive non dichiara la lunghezza
async function leggi(richiesta) {
  if (!richiesta.body) return "";
  const pezzi = [];
  let quanti = 0;
  for await (const p of richiesta.body) {
    quanti += p.byteLength;
    if (quanti > MASSIMO) return null;
    pezzi.push(p);
  }
  return new Blob(pezzi).text();
}

export default {
  async fetch(richiesta, env) {
    if (richiesta.method !== "POST" || new URL(richiesta.url).pathname !== "/invia") return risposta(404, "non-trovato");
    if (!(richiesta.headers.get("content-type") || "").startsWith("application/json")) return risposta(415, "formato");
    const chi = richiesta.headers.get("cf-connecting-ip") || "?";
    if (!(await env.PER_PERSONA.limit({ key: chi })).success) return risposta(429, "troppi");

    let d;
    try {
      const corpo = await leggi(richiesta);
      if (corpo === null) return risposta(413, "troppo-grande");
      d = JSON.parse(corpo);
    } catch { return risposta(400, "formato"); }

    const mail = testo(d?.mail, 200), messaggio = testo(d?.testo, 8000);
    if (!/^[^\s@<>,;"]+@[^\s@<>,;"]+\.[^\s@<>,;"]+$/.test(mail)) return risposta(400, "mail");
    if (!messaggio) return risposta(400, "vuoto");

    const foto = Array.isArray(d.foto) ? d.foto : [];
    if (foto.length > FOTO || !foto.every((f) => typeof f === "string" && f.startsWith("/9j/") && /^[A-Za-z0-9+/]+={0,2}$/.test(f)))
      return risposta(400, "foto");

    let t = messaggio + "\n\nPer rispondere: " + mail + "\n\n--- Dati del computer ---\n" + testo(d.dati, 2000) + "\n";
    const errori = testo(d.errori, 6000);
    if (errori) t += "\n--- Ultimi errori ---\n" + errori + "\n";

    if (!(await env.IN_TUTTO.limit({ key: "tutti" })).success) return risposta(429, "troppi");
    try {
      await env.POSTA.send({
        from: DA, to: A, replyTo: mail, subject: "Assistenza SofiOS", text: t,
        attachments: foto.map((f, i) => ({ content: f, filename: "foto-" + (i + 1) + ".jpg", type: "image/jpeg", disposition: "attachment" })),
      });
    } catch { return risposta(502, "invio"); }
    return risposta(200);
  },
};
