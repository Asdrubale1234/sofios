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
import android.service.autofill.SaveInfo
import android.service.autofill.SaveRequest
import android.text.InputType
import android.view.View
import android.view.autofill.AutofillId
import android.widget.RemoteViews
import java.io.File

/** I campi di accesso trovati nella schermata di un'altra app o di un sito. */
class Modulo(val utente: AutofillId?, val password: AutofillId?, val dominio: String, val pacchetto: String,
             /** quello che c'è scritto nei campi: serve solo per salvare */
             val testoUtente: String = "", val testoPassword: String = "") {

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
            var testoUtente = ""
            var testoPassword = ""
            var testoCandidato = ""
            fun visita(n: AssistStructure.ViewNode) {
                val d = n.webDomain
                if (!d.isNullOrEmpty() && dominio.isEmpty()) dominio = d
                val id = n.autofillId
                if (id != null && n.autofillType == View.AUTOFILL_TYPE_TEXT) {
                    val scritto = n.autofillValue?.takeIf { it.isText }?.textValue?.toString() ?: ""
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
                    if (segreto) {
                        if (password == null) { password = id; if (utente == null) { utente = candidato; testoUtente = testoCandidato } }
                        if (testoPassword.isEmpty()) testoPassword = scritto
                    }
                    else if (nome) { if (utente == null) { utente = id; testoUtente = scritto } }
                    else if (password == null) { candidato = id; testoCandidato = scritto }
                }
                for (i in 0 until n.childCount) visita(n.getChildAt(i))
            }
            for (i in 0 until s.windowNodeCount) visita(s.getWindowNodeAt(i).rootViewNode)
            if (utente == null && password == null) return null
            return Modulo(utente, password, if (pacchetto in BROWSER) dominio else "", pacchetto, testoUtente, testoPassword)
        }
    }
}

/**
 * Compilazione e salvataggio di utente e password nelle altre app e nei siti. Per compilare propone solo
 * «Sblocca la Cassaforte» (la scelta è in CompilaSceltaActivity); per salvare passa quello che è stato scritto a
 * SalvaPasswordActivity, solo in memoria, e niente si scrive senza sbloccare la Cassaforte.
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
        val risposta = FillResponse.Builder().addDataset(set)
        salvataggio(m)?.let { risposta.setSaveInfo(it) }
        callback.onSuccess(risposta.build())
    }

    /** Dice ad Android di chiedere «Salvare?» quando si conferma l'accesso. */
    private fun salvataggio(m: Modulo): SaveInfo? {
        val password = m.password
        val utente = m.utente
        if (password != null) {
            val tipo = SaveInfo.SAVE_DATA_TYPE_PASSWORD or (if (utente != null) SaveInfo.SAVE_DATA_TYPE_USERNAME else 0)
            return SaveInfo.Builder(tipo, arrayOf(password))
                .apply { if (utente != null) setOptionalIds(arrayOf(utente)) }
                .setFlags(SaveInfo.FLAG_SAVE_ON_ALL_VIEWS_INVISIBLE)
                .build()
        }
        // accesso in due passi (prima l'utente, poi la password): si aspetta la seconda schermata
        if (utente != null && Build.VERSION.SDK_INT >= 29) {
            return SaveInfo.Builder(SaveInfo.SAVE_DATA_TYPE_USERNAME, arrayOf(utente)).setFlags(SaveInfo.FLAG_DELAY_SAVE).build()
        }
        return null
    }

    override fun onSaveRequest(request: SaveRequest, callback: SaveCallback) {
        var utente = ""; var password = ""; var dominio = ""; var pacchetto = ""
        for (contesto in request.fillContexts) {
            val m = Modulo.leggi(contesto.structure) ?: continue
            pacchetto = m.pacchetto
            if (m.dominio.isNotEmpty()) dominio = m.dominio
            if (m.testoUtente.isNotEmpty()) utente = m.testoUtente
            if (m.testoPassword.isNotEmpty()) password = m.testoPassword
        }
        if (password.isEmpty() || pacchetto == packageName) { callback.onSuccess(); return }
        DaSalvare.tieni(DaSalvare(utente.trim(), password, dominio, pacchetto))
        val intento = Intent(this, SalvaPasswordActivity::class.java)
        if (Build.VERSION.SDK_INT >= 28) {
            val apri = PendingIntent.getActivity(this, 2, intento, PendingIntent.FLAG_CANCEL_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            callback.onSuccess(apri.intentSender)
        } else {
            callback.onSuccess()
            startActivity(intento.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }
    }
}

/** La password appena scritta: resta solo in memoria, mai dentro un Intent o in un file in chiaro. */
class DaSalvare(val utente: String, val password: String, val dominio: String, val pacchetto: String) {
    companion object {
        private var inAttesa: DaSalvare? = null
        fun tieni(d: DaSalvare) { inAttesa = d }
        fun prendi(): DaSalvare? = inAttesa.also { inAttesa = null }
    }
}
