# Passaggio di consegne · SofiOS PC (chat «SofiOS», fino al 26/11/2026)

Scritto il 23/12/2026 da Claude (chat SofiOS PC). Dice solo cose vere; dove non so, c'è scritto «non so». Niente chiavi o dati personali.

## 1. Obiettivo
SofiOS (Sofi Labs): sistema operativo italiano, Debian 13 + KDE Plasma 6 con live-build. Repo `asdrubale1234/sofios`, ramo di lavoro `claude/jolly-davinci-ltzvwz`. Il tablet è l'app «SofiOS Android» sul ramo `android/schermata-iniziale` (altra chat). Luca non è uno sviluppatore: rispondere SEMPRE in italiano, parole semplici, brevi, UNA domanda alla volta. `main` si tocca solo con permesso esplicito (oggi ha solo la PR #1 con documenti, 23/11). Mai chiavi o password in chat.

## 2. Finito (secondo la mia memoria, fino al 26/11)
- Avvio corretto: tolto `live-media-timeout=60` da `live/auto/config` (cf05d5d).
- Luma (la mascotte): casella comandi, 34 pose, widget sul desktop; Luma dentro Note, Cassaforte, Dispositivi, SoStore, casella (altezza unica 140, `usr/local/lib/sofios/luma.py`); interruttore «Mostra Luma nelle pagine» (casella, tasto destro, voci del menu, pagina «Luma» nelle Impostazioni → Aspetto, quest'ultima NON ancora vista funzionare).
- Stile Apple e icone (821842f), installatore con pagine Aspetto e Assistenti online, slide con Luma, schede dei livelli, ritratto di accesso, sfondo del menu di avvio, SoStore con banner e testate, 6 sfondi nuovi, «Metti nel Dock».
- Schermata «Novità» dopo ogni aggiornamento, una volta sola (`sofios-novita`, `docs/NOVITA.md`, commit 5776c82), provata fuori dal sistema.
- 84 immagini di Nano Banana salvate in `docs/assets/nano/`; strumenti: `tools/genera_immagini.py` (gruppi 7-21), `tools/social.py` (cartelle per i social), `tools/logo_colori.py`, `tools/pose_extra.py`.
- ISO: l'ultima che vedo è `iso-20261125-2149` (run 96, commit a5abee4, 25/11). Contiene Luma nelle pagine, interruttore, pagina Impostazioni, installatore nuovo. NON contiene la schermata Novità.

## 3. In corso
Dopo il 26/11 il ramo ha altri commit che non ricordo (fino al 23/12: File con anteprime e «Manda al tablet», Dispositivi con recupero dei cancellati, avvisi Windows/BitLocker all'installazione, VPN, password dimenticata). Non so chi li abbia scritti. Dopo il 25/11 non vedo una ISO nuova.

## 4. Decisioni approvate da Luca
- Nome mascotte: Luma. Stile Apple uguale su PC e tablet.
- LOGO: uno solo per SofiOS e Sofi Labs: faro con onda a forma di S (scelta «A»). Sofi Labs a un solo colore, ricolorabile per ogni progetto, con sigillo «Un prodotto di Sofi Labs»; file trasparenti (sfondo verde #00FF00 tolto). Il faro attuale resta archiviato in `docs/assets/logo-attuale/`. ChatGPT scartato (gratis finito): si usa Nano Banana, con le icone ChatGPT come modello (`docs/assets/logo-candidati/`).
- Luma: stessa altezza in tutte le pagine (PC 140, tablet 120 dp), interruttore per nasconderla; livello «Windows» dell'installatore lasciato com'è.
- Novità dopo ogni aggiornamento, una volta sola (anche sul tablet).
- Kit social: una cartella per ogni social (`tools/social.py`, misure in `docs/SOCIAL.md`).
- Sito sofilabs.it (altra chat): NON toccare; regole di Luca per il sito: mai «programmi», «software», «Linux», «di Genova»; si dice «giochi, app e sistemi»; ogni cambio con anteprima (390/820/1280 px) e APPROVO; Luca carica a mano lo ZIP su Cloudflare. File che il sito usa e che conviene consegnare con lo stesso nome: `logo-sofi-180.png`, `logo-sofi-64.png`, `og-sofilabs.jpg`.

## 5. Cosa aspetto da Luca
- Che faccia girare `genera.py` sul Mac e mandi gli zip `nuovi-19`, `nuovi-20`, `nuovi-21` (loghi e fondali): alla fine della mia memoria non erano arrivati; dopo non so.
- Scegliere il logo.
- Risposta rimasta aperta: la schermata Novità subito dopo l'aggiornamento o al prossimo accesso (ora: al prossimo accesso).
- Confermare la versione del tablet (0.2 allora; oggi il tablet dice 1.0, versionCode 3).
- Se ha cancellato la chiave Google di Nano Banana: non so.
- Provare la ISO sul PC e, per ultimo, sul T300.

## 6. Provato e non provato
Provato (fuori dal sistema, con PyQt senza schermo): Luma nelle pagine, interruttore, Novità in 6 casi, SoStore con banner, `social.py` con file di prova, trasparenza dal fondo verde.
NON provato: pagina «Luma» nelle Impostazioni (modulo QML mai visto in una ISO); schermata Novità in una ISO; installatore con le slide nuove in macchina virtuale (`installa.yml` non lanciato da me); menu di avvio nuovo; nella prova veloce con patch il widget Luma è comparso piccolo in alto a sinistra (probabile effetto della prova, non verificato su una ISO vera). Tablet: la Cassaforte Android è scritta ma non compilata né provata (suo commit del 21-22/12). Non so se «Manda al tablet» del PC arriva davvero sul tablet.

## 7. Cosa non è su GitHub
- Le immagini generate sul Mac (cartella `uscita`) e la cartella `riferimenti` di `genera.py` (sfondi, pose di Luma, loghi di riferimento): restano sul Mac di Luca. Lo zip che ho dato a Luca stava nel mio computer, perso col cambio di computer; lo script è però in `tools/genera_immagini.py`.
- Le prove sul T300: solo di Luca.
- Sito: repo privato `asdrubale1234/sofilabs.it` (altra chat).

## 8. Prossimo passo consigliato
1) Chiedere a Luca se gli zip `nuovi-19/20/21` sono già stati fatti; scegliere il logo; preparare il kit social e le immagini del sito (consegna a parte, il sito non si tocca). 2) Costruire UNA ISO nuova con tutto (anche le novità del 21-23/12), lanciare `foto.yml` senza patch e `installa.yml`, guardare le foto (pagina Luma nelle Impostazioni, Novità, installatore, widget). 3) Far compilare e provare la Cassaforte Android in CI e provare insieme «Manda al tablet». 4) Poi «FINITO PC» alla chat Android, APK, prova sul T300.

## Trucchi imparati (per non rifare gli stessi errori)
- `gh` normale non funziona qui (GraphQL rifiutato): usare `gh api` REST.
- Le foto del ramo `schermate` vengono sovrascritte a ogni prova: scaricarle con `git fetch origin +schermate:refs/remotes/origin/schermate` (con il `+`, altrimenti resta la versione vecchia).
- Due volte ho svuotato un file scrivendo `open(p,"w").write(open(p).read())`: leggere PRIMA in una variabile.
- La prova veloce (`foto.yml` con `patch=si`) copia i file nuovi su una ISO vecchia: può mostrare cose diverse dalla ISO vera.
- Nano Banana non fa lo sfondo trasparente: chiedere verde #00FF00 e toglierlo con `tools/social.py` o `tools/pose_extra.py`.

---

# Parte Android (scritta dalla chat del tablet il 23/12/2026, riportata qui senza cambiarne il senso)

1. **Obiettivo:** una sola app Android generica (Kotlin, nessuna libreria, nessun servizio sempre acceso) che fa da schermata iniziale e contiene le app SofiOS: Note, File, Cassaforte (formato KeePass uguale al PC), Impostazioni, Luma con casella comandi, assistenti online, Dispositivi. Stesso stile e nomi del PC. Tablet di prova: Teclast T40HD (Android 13, SofiOS come Home).
2. **Finito:** l'ultima versione PROVATA è la 0.2 (commit ebb584a, 25/11, CI e simulatore OK): tema scuro/chiaro, sfondi, Luma (34 pose, 26% dello schermo, interruttore e comandi), icone Apple, Dock, primo avvio, Novità, Dispositivi (Syncthing), app facoltative degli assistenti. Commit del 21-22/12 che la chat non ricorda (letti solo nei titoli): icona con logo Sofi Labs (c64583d), «Benvenuto: meno scritte» (8106b66), versione 1.0 / versionCode 3 (2163fb6), Cassaforte: importazione CSV, cambio password principale, foglio di recupero, codici a 6 cifre, compilazione nelle app (959dc13), salvataggio password da altre app (7e0105b).
3. **In corso:** ramo `android/schermata-iniziale` (ultimo commit 7e0105b, 22/12). Altro ramo: `materiali-sito-sofilabs` (4da4e96, 6/12: 8 schermate vere dell'ISO e COSA-C-E.md per il sito; non unito a main).
4. **Decisioni di Luca:** internet solo verso 127.0.0.1 (Syncthing-Fork); app degli assistenti facoltative dal Play Store; tema chiaro anche sul tablet; mascotte Luma; sfondi con logo; stile Apple; Dock; niente su main senza permesso. Dai titoli dei commit: logo Sofi Labs per l'icona e meno scritte nel benvenuto (approvati il 21/12).
5. **Aspetta da Luca:** prova dell'APK sul T40HD e suo ok. Non sa altro di nuovo dopo il 6/12.
6. **Provato / non provato:** fino alla 0.2 tutto nel tablet simulato della CI. NON provato sul tablet vero: versioni dopo le prime (velocità, sincronizzazione vera con Syncthing-Fork e col PC, foto, nomi dei pacchetti Play Store degli assistenti). I due commit Cassaforte del 21-22/12 sono NON compilati e NON provati (lo dicono i loro messaggi). Ultimo APK: CI al commit c64583d (21/12, 20:45 UTC): dopo il 25/11 ma PRIMA di benvenuto ridotto, versione 1.0 e Cassaforte nuova. **«Manda al tablet» dal PC: non so; nel codice Android non c'è nulla che lo riceva (cercata la frase, nessun risultato).**
7. **Non su GitHub:** tutto ciò che conosce è sul ramo. Su main (fermo al 23/11, 4e97a9b) non c'è niente del tablet. Non esiste una chiave per il Play Store (quella nel repository è di prova). Cosa sta solo sul Mac di Luca: non so.
8. **Prossimo passo:** far partire la prova automatica sull'ultimo commit (compila la Cassaforte nuova, mai compilata) e correggere gli errori; poi APK nuovo e una lista breve da provare sul T40HD (benvenuto, Dock, Cassaforte, Dispositivi); poi decidere con Luca l'unione in main e il Play Store (chiave vera, scheda).

---

# Dettagli piccoli ancora aperti (aggiunti alla chiusura, 23/12/2026)

- **Novità:** il file `usr/share/sofios/novita/1.json` è stato scritto il 25/11 con le cose di quel giro (Luma, interruttore, sfondi, SoStore). Con tutte le novità del 21-23/12 va riscritto prima di pubblicare un aggiornamento. La numerazione delle novità segue il file `/etc/sofios/versione` (nella ISO vale 0; il primo aggiornamento è 1). Il tablet usa la sua numerazione (1.0, `versionCode` 3): non sono la stessa cosa.
- **Widget di Luma:** nella prova veloce (`foto.yml` con `patch=si`) è comparso piccolo in alto a sinistra invece che in basso a destra. Non ho verificato su una ISO vera se è un difetto o un effetto della prova.
- **Pagina «Luma» nelle Impostazioni:** è un modulo QML (`usr/share/kpackage/kcms/kcm_sofios_luma`); la categoria «Aspetto» (`appearance`) e il nome del modulo non sono stati verificati in una ISO. Il pulsante «Luma sul desktop» usa `busctl` verso Plasma come il Dock: anche questo non provato dal vivo.
- **Foto del sistema acceso:** esistono esecuzioni di `foto.yml` del 23/12 riuscite, ma io non ho guardato le foto. Va guardata soprattutto la foto `impostazioni-luma-pagina`, se c'è. Il ramo `schermate` va scaricato con `git fetch origin +schermate:refs/remotes/origin/schermate`.
- **Commit del 23/12 con `[skip ci]`:** non hanno fatto partire nessuna ISO. Per avere una ISO nuova va lanciata a mano (`build-iso.yml` sul ramo `claude/jolly-davinci-ltzvwz`).
- **Immagini Nano Banana:** `genera.py` fa i gruppi 7-21 (loghi di SofiOS, di Sofi Labs, fondali social e sito). Prima di rilanciarlo sul Mac: `rm -rf uscita/19-logo uscita/20-sofi-labs` (i vecchi loghi non avevano lo sfondo verde). Servono nella cartella `riferimenti` anche `logo-modello-scuro.jpg` e `logo-modello-chiaro.jpg` (sono le icone fatte con ChatGPT, copie in `docs/assets/logo-candidati/`) e `logo-attuale-scuro.jpg` / `logo-attuale-chiaro.jpg`. Gli zip si chiamano `nuovi-NN-....zip`; l'ultima volta sono arrivati solo quelli fino al 18.
- **Kit social (`tools/social.py`):** provato solo con file di prova. Si aspetta, in una cartella, questi nomi: `icona.png`, `marchio-scuro.png`, `marchio-chiaro.png`, `sigillo-scuro.png`, `sigillo-chiaro.png`, `banner-youtube.jpg`, `banner-largo-scuro.jpg`, `banner-largo-chiaro.jpg`, `sito-header.jpg`, `miniatura.jpg`, `verticale.jpg`. Le misure dei social cambiano: ricontrollarle prima di caricare.
- **Per il sito (chat «regia sito + Album Club», non toccare il sito):** quando il logo è scelto servono: `logo-sofi-180.png`, `logo-sofi-64.png`, `og-sofilabs.jpg` con gli stessi nomi, più SVG, versione orizzontale, monocromatica chiara e scura, favicon `.ico`, icone 192 e 512. L'SVG del simbolo a un colore NON è ancora stato fatto.
- **Livello «Windows» dell'installatore:** la scheda ha una finestra con quattro riquadri colorati che somiglia al logo Microsoft. Luca ha detto di lasciarla; da rivedere prima di pubblicare in pubblico.
- **Chiave Google (Nano Banana):** Luca doveva cancellare quella che aveva incollato in chat. Non so se l'ha fatto.
- **Rami e release vecchi su GitHub:** la pulizia è a carico di Luca, non fatta. Il repo non è ancora privato (era previsto dopo le prove).
- **Problema T300 (avvio):** problema separato; la prova finale la fa Luca, per ultima.
- **Chat collegate:** tablet `session_01VnBgzTE91jHev4wyTXA88F` (ferma dal 6/12 ma ha risposto il 23/12); sito + Album Club `session_01VnBgzVq42E2ft7LTjdsY3F`. I commit del tablet portano anche un altro identificativo di sessione, quindi altre chat hanno lavorato sul tablet: non so quante.
- **Computer di lavoro:** il 23/12 il computer di questa chat è stato cambiato: sono andati persi i file fuori da GitHub (lo zip con `genera.py` e i riferimenti, le foto scaricate). Quello che serve è su GitHub o sul Mac di Luca.
