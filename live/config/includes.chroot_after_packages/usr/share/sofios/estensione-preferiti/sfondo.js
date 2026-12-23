// Ogni minuto: manda i preferiti al programma di SofiOS e applica quello che arriva dagli altri computer.
const RADICI = ["toolbar_____", "menu________", "unfiled_____"];
let inCorso = false;

async function elenco() {
  const fuori = [];
  async function giro(nodo, cartelle) {
    for (const x of nodo.children || []) {
      if (x.url) { if (/^(https?|ftp):/.test(x.url)) fuori.push({ c: cartelle, u: x.url, t: x.title, id: x.id }); }
      else if (x.type === "folder") await giro(x, cartelle.concat(x.title));
    }
  }
  for (const r of RADICI) await giro((await browser.bookmarks.getSubTree(r))[0], [r]);
  return fuori;
}

async function cartella(percorso) {
  let id = percorso[0];
  for (const nome of percorso.slice(1)) {
    const figli = await browser.bookmarks.getChildren(id);
    const gia = figli.find(x => !x.url && x.type === "folder" && x.title === nome);
    id = gia ? gia.id : (await browser.bookmarks.create({ parentId: id, title: nome })).id;
  }
  return id;
}

async function allinea() {
  if (inCorso) return;
  inCorso = true;
  try {
    const qui = await elenco();
    const r = await browser.runtime.sendNativeMessage("org.sofios.preferiti", { elenco: qui.map(({ c, u, t }) => ({ c, u, t })) });
    for (const x of r.togli) {
      for (const y of qui.filter(y => y.u === x.u && JSON.stringify(y.c) === JSON.stringify(x.c))) await browser.bookmarks.remove(y.id);
    }
    for (const x of r.aggiungi) {
      if (RADICI.includes(x.c[0])) await browser.bookmarks.create({ parentId: await cartella(x.c), title: x.t, url: x.u });
    }
  } catch (e) { console.log("Preferiti SofiOS:", e.message); }
  inCorso = false;
}

browser.alarms.create("preferiti", { delayInMinutes: 1, periodInMinutes: 1 });
browser.alarms.onAlarm.addListener(allinea);
