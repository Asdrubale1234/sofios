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
