package it.sofilabs.sofios

import android.app.PendingIntent
import android.app.assist.AssistStructure
import android.content.Intent
import android.os.Build
import android.os.CancellationSignal
import android.service.autofill.AutofillService
import android.service.autofill.Dataset
import android.service.autofill.FillCallback
import android.service.autofill.FillRequest
import android.service.autofill.FillResponse
import android.service.autofill.SaveCallback
import android.service.autofill.SaveRequest
import android.text.InputType
import android.view.View
import android.view.autofill.AutofillId
import android.widget.RemoteViews
import java.io.File

/** I campi di accesso trovati nella schermata di un'altra app o di un sito. */
class Modulo(val utente: AutofillId?, val password: AutofillId?, val dominio: String, val pacchetto: String) {

    companion object {
        /** Solo a questi programmi si crede quando dicono quale sito stanno mostrando: un'app qualsiasi potrebbe mentire. */
        private val BROWSER = setOf("com.android.chrome", "org.mozilla.firefox", "org.mozilla.fennec_fdroid",
            "com.brave.browser", "com.microsoft.emmx", "com.opera.browser", "com.vivaldi.browser",
            "com.sec.android.app.sbrowser", "com.duckduckgo.mobile.android", "org.chromium.chrome")

        private val PAROLE_UTENTE = listOf("user", "utente", "email", "e-mail", "login", "account")

        fun leggi(s: AssistStructure): Modulo? {
            val pacchetto = s.activityComponent?.packageName ?: return null
            var utente: AutofillId? = null
            var password: AutofillId? = null
            var candidato: AutofillId? = null        // ultimo campo di testo prima della password
            var dominio = ""
            fun visita(n: AssistStructure.ViewNode) {
                val d = n.webDomain
                if (!d.isNullOrEmpty() && dominio.isEmpty()) dominio = d
                val id = n.autofillId
                if (id != null && n.autofillType == View.AUTOFILL_TYPE_TEXT) {
                    val indizi = n.autofillHints?.map { it.lowercase() } ?: emptyList()
                    val html = n.htmlInfo?.attributes?.associate { it.first.lowercase() to it.second.lowercase() } ?: emptyMap()
                    val tipo = n.inputType and (InputType.TYPE_MASK_CLASS or InputType.TYPE_MASK_VARIATION)
                    val segreto = indizi.any { "password" in it } || html["type"] == "password" ||
                        tipo == (InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD) ||
                        tipo == (InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD) ||
                        tipo == (InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD)
                    val testo = listOfNotNull(n.idEntry, n.hint, html["name"], html["id"], html["autocomplete"]).joinToString(" ").lowercase()
                    val nome = indizi.any { it.startsWith("username") || it.startsWith("email") } || html["type"] == "email" ||
                        PAROLE_UTENTE.any { it in testo }
                    if (segreto) { if (password == null) { password = id; if (utente == null) utente = candidato } }
                    else if (nome) { if (utente == null) utente = id }
                    else if (password == null) candidato = id
                }
                for (i in 0 until n.childCount) visita(n.getChildAt(i))
            }
            for (i in 0 until s.windowNodeCount) visita(s.getWindowNodeAt(i).rootViewNode)
            if (utente == null && password == null) return null
            return Modulo(utente, password, if (pacchetto in BROWSER) dominio else "", pacchetto)
        }
    }
}

/**
 * Compilazione di utente e password nelle altre app e nei siti. Il servizio non vede mai le password: propone solo
 * «Sblocca la Cassaforte»; la scelta avviene nella schermata CompilaSceltaActivity, dopo lo sblocco.
 */
class CompilaModuliService : AutofillService() {

    override fun onFillRequest(request: FillRequest, cancellationSignal: CancellationSignal, callback: FillCallback) {
        val struttura = request.fillContexts.lastOrNull()?.structure
        val m = struttura?.let { Modulo.leggi(it) }
        if (m == null || m.pacchetto == packageName || !File(Cartella.password(this), "cassaforte.kdbx").exists()) {
            callback.onSuccess(null); return
        }
        val riga = RemoteViews(packageName, android.R.layout.simple_list_item_1).apply {
            setTextViewText(android.R.id.text1, "Sblocca la Cassaforte")
        }
        // il sistema aggiunge all'intento la struttura della schermata: per questo dev'essere modificabile (Android 12+)
        val flag = PendingIntent.FLAG_CANCEL_CURRENT or (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0)
        val apri = PendingIntent.getActivity(this, 1, Intent(this, CompilaSceltaActivity::class.java), flag)
        val ids = listOfNotNull(m.utente, m.password).toTypedArray()
        @Suppress("DEPRECATION")
        val set = Dataset.Builder(riga).setAuthentication(apri.intentSender).apply { for (id in ids) setValue(id, null) }.build()
        callback.onSuccess(FillResponse.Builder().addDataset(set).build())
    }

    /** Il salvataggio di password nuove dalle altre app non c'è ancora: si aggiungono dalla Cassaforte. */
    override fun onSaveRequest(request: SaveRequest, callback: SaveCallback) { callback.onSuccess() }
}
