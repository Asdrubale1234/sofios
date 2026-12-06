# SofiOS: cosa c'è davvero (per la pagina di sofilabs.it)

Scritto il 6 dicembre 2026 dalla chat del tablet. Solo cose che ho potuto controllare nei file e nei risultati delle prove del progetto.
Dove non so, scrivo «non so». Nessuna modifica a `main`: questo è il ramo `materiali-sito-sofilabs`.

## 1. L'ultima ISO
- **Nome:** `iso-20261125-2149`. **Data:** 25 novembre 2026, ore 21:50 (ora UTC).
- **Costruita da:** commit `a5abee4` del ramo `claude/jolly-davinci-ltzvwz`. **Non da `main`**: `main` è fermo al 23 novembre (commit `4e97a9b`).
- **Dimensione:** circa 3,3 GB, in 2 parti (circa 2,0 + 1,3 GB) più `sha256.txt`. Per riunirle: `cat sofios.iso.part* > sofios.iso` (Mac e Linux) oppure `copy /b` (Windows).
- **Cosa contiene** (letto nel codice di quel commit e nei documenti del progetto):
  - installatore in italiano con 4 livelli (Base, Base + Android, Base + Windows, Completo) e pagine «Aspetto» e «Assistenti online»;
  - SoStore (negozio nostro) con assistenti online, programmi Windows e app Android;
  - tema scuro e tema chiaro con sfondi nuovi;
  - Luma, la mascotte, con casella dei comandi e pagina «Luma» nelle Impostazioni;
  - app nostre: Cassaforte Password, Note, Assistenza, Informazioni, Benvenuto, programma «Dispositivi» (sincronizzazione).
- **Cosa NON contiene:** la schermata «Novità dopo un aggiornamento». È nel commit `5776c82`, più recente (25 novembre, ore 21:54).
- Sotto c'è Debian 13 con KDE Plasma. Il progetto non mostra questi nomi all'utente, tranne nei Crediti, per obbligo di licenza. Cosa dire in pubblico: decide Luca.
- Il documento `docs/STATO-DEL-LAVORO.md` è del 23 novembre e in parte è superato (cita un'ISO precedente).

## 2. Luma oggi
**Fa** (elenco scritto nel programma, versione `a5abee4`): aprire e chiudere un programma; installare e disinstallare (chiede sempre conferma); cercare file nel computer; volume; luminosità; tema scuro o chiaro; fare una schermata; «cerca su internet…» apre il browser; «nascondi Luma» e «mostra Luma».
**Visto nelle foto** (macchina virtuale, vedi punto 3): la casella con l'elenco «aiuto»; dopo un comando di volume e uno di luminosità Luma risponde «Fatto.» (la frase scritta non si vede nella foto, solo nel registro della prova); un nome sbagliato risponde «Non trovo un programma chiamato…»; «apri» mostra l'elenco «Quale intendi?».
**Non confermato dalle foto** (dopo il comando la finestra si chiude e il desktop resta scuro): «cerca file», «metti il tema chiaro», «fai una schermata». Non so se hanno funzionato in quella prova.
**Difetto visto:** nella foto di «apri» l'elenco mostra «Impostazioni di sistema **KDE**»: il nome del sistema sotto compare tra i programmi che Luma propone. Non ho usato quella foto.
**Non so** se «chiudi», «installa» e «disinstalla» sono stati provati sull'ISO: non li ho visti nelle foto.
**È ancora solo un'idea:** un assistente con intelligenza artificiale (anche con modello sul computer, facoltativo). Oggi Luma non usa intelligenza artificiale: capisce frasi semplici con regole sul testo e non invia nulla all'esterno.

## 3. Cosa è stato provato
- **Macchina virtuale, con foto vere.** Le foto qui accanto vengono dalla prova «Schermate della ISO», esecuzione 45692788450 del 25 novembre (ore 20:13 UTC). Attenzione: **non è esattamente l'ISO 2149.** È l'ISO `iso-20261125-1724` con le modifiche del ramo (commit `010d02b`) applicate al volo («prova veloce»). Pose di Luma, sfondi e dettagli possono differire dalla 2149. La prova era «corta»: le prove di Windows e Android sono state saltate.
- **Collaudo automatico del sistema acceso:** il documento del 23 novembre dice «0 problemi». Non l'ho ricontrollato sull'ISO 2149.
- **Non provato su un computer vero:** audio, risoluzione, Wi-Fi, installazione accanto a Windows, Secure Boot. Anche l'installazione completa sull'ISO 2149 e il collegamento vero tra computer e tablet: non so se siano stati provati.
- Il T300 (computer di Luca) è previsto per ultimo, con l'ISO finale. Non so se sia già stato provato.

## 4. Tablet Android, versione 0.2
È un'**app Android** (schermata iniziale SofiOS), non un sistema operativo. Ramo `android/schermata-iniziale`, ultimo commit di codice `ebb584a` del 25 novembre (versione 0.2, codice 2). Dopo non è cambiato niente.
**Si può dire** (provato nel tablet simulato della prova automatica, esito OK):
- schermata iniziale con Dock; Dock personalizzabile con le proprie app;
- Note, File, Cassaforte compatibile con quella del computer (formato KeePass), Impostazioni;
- Luma con casella dei comandi e pose diverse secondo cosa succede; si può nascondere nelle pagine;
- tema scuro e chiaro, sfondi nuovi; assistenti online (nel browser, o con la loro app se la installi);
- schermata «Novità» dopo gli aggiornamenti;
- sincronizzazione di note, password, foto e file con il computer, solo in casa, tramite l'app a parte Syncthing-Fork.
**Non si può dire:**
- che sia provata sul tablet vero: non è stata provata nelle versioni nuove (Luca ha provato solo le prime versioni);
- che sia sul Play Store: non lo è, e non c'è un link pubblico. Esiste solo un APK di prova con chiave di prova;
- che la sincronizzazione funzioni tra tablet e computer veri: ho provato solo la parte di comunicazione con un Syncthing in laboratorio;
- che le foto si sincronizzino, né dati di velocità;
- che Luma sul tablet faccia tutto come sul computer: Android non permette di chiudere e installare programmi in silenzio.

## 5. Link per scaricare o provare la ISO
- **Esiste** ed è già pubblico: il repository `Asdrubale1234/sofios` è pubblico, e la pagina dei rilasci è `https://github.com/Asdrubale1234/sofios/releases/tag/iso-20261125-2149`. Chiunque abbia il link può scaricare l'ISO.
- **Si può metterlo sul sito?** Tecnicamente sì. Non so se si debba: decide Luca. Cose che pesano e che non so risolvere:
  - nel repository non c'è un file di licenza;
  - dentro ci sono loghi di terzi (gli assistenti online) e immagini generate con Nano Banana: non so se si possono ridistribuire;
  - l'ISO non è stata provata su un computer vero.

## Schermate in `schermate/` (1280×800, senza dati personali; l'ora è quella della macchina virtuale)
| File | Cosa mostra | Foto di origine |
|---|---|---|
| 01 | Desktop scuro con Luma e la barra delle app | 101 |
| 02 | Desktop tema chiaro | 060 |
| 03 | SoStore scuro, con il banner | 053 |
| 04 | SoStore chiaro, assistenti online | 066 |
| 05 | Installatore, scelta dei livelli | 134 |
| 06 | Luma con la casella dei comandi | 103 |
| 07 | Luma risponde «Fatto.» dopo un comando di volume | 105 |
| 08 | Cassaforte Password (creazione) | 036 |

**Non ho fatto** perché non esistono foto vere sull'ISO: schermata «Novità», programma «Dispositivi», installatore con la pagina «Assistenti online» (e «Aspetto»), cassaforte sbloccata. Non le ho finte.
Nelle foto 01, 02 e 03 Luma si vede in alto a sinistra, sopra l'icona «Installa SofiOS» della versione live: è così nella prova, non l'ho ritoccata.
La foto 04 mostra i loghi di terzi degli assistenti: vedi punto 5.
