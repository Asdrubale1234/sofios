package it.sofilabs.sofios

import android.app.Activity
import android.app.assist.AssistStructure
import android.content.Intent
import android.os.Bundle
import android.text.InputType
import android.view.WindowManager
import android.view.autofill.AutofillManager
import android.view.autofill.AutofillValue
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.RemoteViews
import android.widget.ScrollView
import android.service.autofill.Dataset
import android.content.pm.ApplicationInfo
import it.sofilabs.sofios.cassaforte.Extra
import it.sofilabs.sofios.cassaforte.Kdbx
import it.sofilabs.sofios.cassaforte.PasswordSbagliata
import it.sofilabs.sofios.cassaforte.Voce
import java.io.File

/** Si apre sopra l'altra app: sblocca la Cassaforte e fa scegliere quale password compilare. */
class CompilaSceltaActivity : Activity() {

    private var kdbx: Kdbx? = null
    private var modulo: Modulo? = null
    private lateinit var colonna: LinearLayout

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setResult(RESULT_CANCELED, Intent().putExtras(Bundle.EMPTY))
        if ((applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) == 0) {
            window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        }
        @Suppress("DEPRECATION")
        val struttura = intent.getParcelableExtra<AssistStructure>(AutofillManager.EXTRA_ASSIST_STRUCTURE)
        modulo = struttura?.let { Modulo.leggi(it) }
        if (modulo == null) { finish(); return }
        colonna = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(24), dp(24), dp(24), dp(24)); setBackgroundColor(Stile.FONDO)
        }
        setContentView(ScrollView(this).apply { isFillViewport = true; setBackgroundColor(Stile.FONDO); addView(colonna) })
        chiediPassword("")
        if (Impronta.attiva(this)) conImpronta()
    }

    private fun conImpronta() = Impronta.leggi(this) { pw -> if (pw != null && !isDestroyed) apri(pw) }

    private fun aggiungi(v: android.view.View) =
        colonna.addView(v, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(10) })

    private fun chiediPassword(errore: String) {
        colonna.removeAllViews()
        aggiungi(Stile.testo(this, "Cassaforte Password", 22f, Stile.TESTO, true))
        val campo = EditText(this).apply {
            hint = "Password principale"; setHintTextColor(Stile.PICCOLO); setTextColor(Stile.TESTO); setSingleLine()
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            importantForAutofill = android.view.View.IMPORTANT_FOR_AUTOFILL_NO
        }
        aggiungi(campo)
        if (errore.isNotEmpty()) aggiungi(Stile.testo(this, errore, 14f, Stile.ORO_TESTO))
        aggiungi(Stile.bottone(this, "Sblocca", Stile.ORO, Stile.SU_ORO) { apri(campo.text.toString()) })
        if (Impronta.attiva(this)) aggiungi(Stile.bottone(this, "Usa l'impronta", Stile.SECONDARIO, Stile.TESTO) { conImpronta() })
    }

    private fun apri(password: String) {
        colonna.removeAllViews()
        aggiungi(Stile.testo(this, "Sblocco in corso…", 16f, Stile.TESTO))
        Thread {
            var k: Kdbx? = null
            var errore = ""
            try { k = Kdbx.apri(File(Cartella.password(this), "cassaforte.kdbx").readBytes(), password) }
            catch (e: PasswordSbagliata) { errore = "Password sbagliata." }
            catch (e: Exception) { errore = "Non riesco ad aprire la cassaforte." }
            catch (e: OutOfMemoryError) { errore = "Memoria insufficiente." }
            runOnUiThread {
                if (isDestroyed) { k?.dimentica() }
                else if (k == null) chiediPassword(errore)
                else { kdbx = k; elenca(false) }
            }
        }.start()
    }

    private fun elenca(tutte: Boolean) {
        val k = kdbx ?: return
        val m = modulo ?: return
        val luogo = m.dominio.ifEmpty { m.pacchetto }
        val adatte = k.voci().filter {
            if (m.dominio.isNotEmpty()) Extra.stessoSito(m.dominio, it.sito) else it.sito == "androidapp://${m.pacchetto}"
        }
        val voci = (if (tutte) k.voci() else adatte).sortedBy { it.titolo.lowercase() }
        colonna.removeAllViews()
        aggiungi(Stile.testo(this, "Compila in: $luogo", 18f, Stile.TESTO, true))
        if (tutte) aggiungi(Stile.testo(this, "Controlla che la password scelta sia proprio di «$luogo».", 14f, Stile.ORO_TESTO))
        else if (adatte.isEmpty()) aggiungi(Stile.testo(this, "Nessuna password salvata per questo posto.", 14f, Stile.PICCOLO))
        for (v in voci) aggiungi(Stile.bottone(this, v.titolo + (if (v.utente.isEmpty()) "" else " · " + v.utente),
            Stile.SECONDARIO, Stile.TESTO) { compila(v) })
        if (!tutte) aggiungi(Stile.bottone(this, "Cerca tra tutte", Stile.ORO, Stile.SU_ORO) { elenca(true) })
        aggiungi(Stile.bottone(this, "Annulla", Stile.SECONDARIO, Stile.TESTO) { finish() })
    }

    private fun compila(v: Voce) {
        val m = modulo ?: return
        val riga = RemoteViews(packageName, android.R.layout.simple_list_item_1).apply { setTextViewText(android.R.id.text1, v.titolo) }
        @Suppress("DEPRECATION")
        val set = Dataset.Builder(riga).apply {
            m.utente?.let { setValue(it, AutofillValue.forText(v.utente)) }
            m.password?.let { setValue(it, AutofillValue.forText(v.password)) }
        }.build()
        setResult(RESULT_OK, Intent().putExtra(AutofillManager.EXTRA_AUTHENTICATION_RESULT, set))
        finish()
    }

    override fun onStop() {
        super.onStop()
        if (kdbx != null) finish()      // uscendo, la cassaforte si richiude
    }

    override fun onDestroy() { kdbx?.dimentica(); kdbx = null; super.onDestroy() }

    private fun dp(v: Int) = Stile.dp(this, v)
}
