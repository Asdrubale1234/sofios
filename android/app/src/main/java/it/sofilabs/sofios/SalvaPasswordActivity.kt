package it.sofilabs.sofios

import android.app.Activity
import android.content.pm.ApplicationInfo
import android.os.Bundle
import android.text.InputType
import android.view.View
import android.view.WindowManager
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Toast
import it.sofilabs.sofios.cassaforte.Extra
import it.sofilabs.sofios.cassaforte.Kdbx
import it.sofilabs.sofios.cassaforte.PasswordSbagliata
import it.sofilabs.sofios.cassaforte.Voce
import java.io.File

/** Si apre dopo il «Salva» di Android: sblocca la Cassaforte (l'impronta compare da sola) e salva o aggiorna. */
class SalvaPasswordActivity : Activity() {

    private var dati: DaSalvare? = null
    private var kdbx: Kdbx? = null
    private var impronta = false            // il tasto compare solo se la richiesta dell'impronta è stata chiusa
    private lateinit var colonna: LinearLayout

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Stile.carica(this)
        if ((applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) == 0) {
            window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        }
        dati = DaSalvare.prendi()
        if (dati == null) { finish(); return }
        colonna = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(24), dp(24), dp(24), dp(24)); setBackgroundColor(Stile.FONDO)
        }
        setContentView(ScrollView(this).apply { isFillViewport = true; setBackgroundColor(Stile.FONDO); addView(colonna) })
        chiediPassword("")
        if (Impronta.attiva(this)) conImpronta()
    }

    private fun conImpronta() {
        Impronta.leggi(this) { pw ->
            if (!isDestroyed && kdbx == null) {
                if (pw != null) apri(pw) else { impronta = Impronta.attiva(this); chiediPassword("") }
            }
        }
    }

    private fun aggiungi(v: View) = colonna.addView(v, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(10) })

    private fun intestazione(titolo: String) {
        val d = dati ?: return
        colonna.removeAllViews()
        aggiungi(Stile.testo(this, titolo, 22f, Stile.TESTO, true))
        aggiungi(Stile.testo(this, "Sito o app: " + d.dominio.ifEmpty { d.pacchetto }, 16f, Stile.TESTO))
        if (d.utente.isNotEmpty()) aggiungi(Stile.testo(this, "Utente: " + d.utente, 16f, Stile.TESTO))
        aggiungi(Stile.testo(this, "Password: ••••••••••", 16f, Stile.TESTO))
    }

    private fun nonSalvare() = aggiungi(Stile.bottone(this, "Non salvare", Stile.SECONDARIO, Stile.TESTO) { finish() })

    private fun chiediPassword(errore: String) {
        intestazione("Salvare questa password?")
        val campo = EditText(this).apply {
            hint = "Password principale della Cassaforte"; setHintTextColor(Stile.PICCOLO); setTextColor(Stile.TESTO); setSingleLine()
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
        }
        aggiungi(campo)
        if (errore.isNotEmpty()) aggiungi(Stile.testo(this, errore, 14f, Stile.ORO_TESTO))
        aggiungi(Stile.bottone(this, "Sblocca e salva", Stile.ORO, Stile.SU_ORO) { apri(campo.text.toString()) })
        if (impronta) aggiungi(Stile.bottone(this, "Riprova con l'impronta", Stile.SECONDARIO, Stile.TESTO) { conImpronta() })
        nonSalvare()
    }

    private fun file() = File(Cartella.password(this), "cassaforte.kdbx")

    private fun apri(password: String) {
        val d = dati ?: return
        intestazione("Sblocco in corso…")
        Thread {
            var k: Kdbx? = null
            var errore = ""
            try { k = Kdbx.apri(file().readBytes(), password) }
            catch (e: PasswordSbagliata) { errore = "Password sbagliata." }
            catch (e: Exception) { errore = "Non riesco ad aprire la cassaforte." }
            catch (e: OutOfMemoryError) { errore = "Memoria insufficiente." }
            runOnUiThread {
                if (isDestroyed) { k?.dimentica() }
                else if (k == null) chiediPassword(errore)
                else {
                    kdbx = k
                    val stessa = Extra.voceDaAggiornare(k.voci(), d.dominio, d.pacchetto, d.utente)
                    if (stessa == null) salva(null)
                    else if (stessa.password == d.password) fine("C'è già nella Cassaforte.")
                    else chiediAggiornamento(stessa)
                }
            }
        }.start()
    }

    private fun chiediAggiornamento(v: Voce) {
        intestazione("Aggiornare la password?")
        aggiungi(Stile.testo(this, "In «" + v.titolo + "» ce n'è una diversa. Quella di prima resta nella cronologia.", 14f, Stile.ORO_TESTO))
        aggiungi(Stile.bottone(this, "Aggiorna", Stile.ORO, Stile.SU_ORO) { salva(v) })
        nonSalvare()
    }

    private fun salva(vecchia: Voce?) {
        val k = kdbx ?: return
        val d = dati ?: return
        dati = null                          // un secondo tocco non salva due volte
        if (vecchia == null) {
            val sito = if (d.dominio.isNotEmpty()) "https://" + d.dominio else "androidapp://" + d.pacchetto
            k.aggiungi(d.dominio.ifEmpty { nomeApp(d.pacchetto) }, d.utente, d.password, sito, "")
        } else {
            vecchia.password = d.password
            k.modifica(vecchia)
        }
        Thread {
            val riuscito = try { Extra.scriviSicuro(file(), k.salva()); true } catch (e: Exception) { false } finally { k.dimentica() }
            runOnUiThread { fine(if (riuscito) "Salvata in SofiOS Cassaforte." else "Non riesco a salvare: controlla lo spazio.") }
        }.start()
    }

    private fun nomeApp(pacchetto: String): String = try {
        packageManager.getApplicationLabel(packageManager.getApplicationInfo(pacchetto, 0)).toString()
    } catch (e: Exception) { pacchetto }

    private fun fine(messaggio: String) {
        Toast.makeText(applicationContext, messaggio, Toast.LENGTH_LONG).show()
        finish()
    }

    override fun onStop() {
        super.onStop()
        if (kdbx != null) finish()           // uscendo, la cassaforte si richiude
    }

    // la chiave non si cancella mentre il file è ancora in scrittura: resta al programma, che la lascia andare
    override fun onDestroy() { if (dati != null) kdbx?.dimentica(); kdbx = null; super.onDestroy() }

    private fun dp(v: Int) = Stile.dp(this, v)
}
