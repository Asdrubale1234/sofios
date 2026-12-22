# Server di Assistenza (Cloudflare)

Scritto e provato con posta finta. **Non pubblicato.** Si pubblica solo dopo APPROVO.
La posta di sofilabs.it sta su iCloud: **non attivare Email Routing sul dominio principale e non toccare i record MX esistenti.**

1. Cloudflare → Compute → Email Service → Email Sending → Onboard Domain: il sotto-dominio `invio.sofilabs.it`.
2. Email Routing → Destination addresses: aggiungere `assistenza@sofilabs.it` e premere il link che arriva.
   Se la pagina chiede di attivare il routing sul dominio, o di cambiare gli MX: fermarsi.
3. In questa cartella: `npx wrangler deploy` (crea solo `aiuto.sofilabs.it`).
4. Prova vera: scrivere dall'app e controllare che arrivi (anche nella posta indesiderata).

Prove senza rete: `node server/assistenza/prova.mjs` dalla radice del repository.
