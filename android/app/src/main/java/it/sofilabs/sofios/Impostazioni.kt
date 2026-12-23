package it.sofilabs.sofios

import android.content.Context
import org.json.JSONException
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.util.Calendar

/**
 * Tema e Luma uguali al computer: un file per voce in SofiOS/Impostazioni, vince l'ultima modifica.
 * Stesso formato del PC (impostazioni_sync.py): tema.json = ["chiaro"], ["scuro"] o ["auto","0700","1900"]; luma.json = true/false.
 */
object Impostazioni {

    fun allinea(c: Context) {
        if (!Cartella.permesso(c)) return
        try {
            val dir = File(Cartella.radice(c), "Impostazioni").apply { mkdirs() }
            voce(c, File(dir, "tema.json"), "tema", if (Stile.chiaro) "[\"chiaro\"]" else "[\"scuro\"]") { t ->
                val vuoleChiaro = quale(t) ?: return@voce null
                Stile.imposta(c, vuoleChiaro)
                if (vuoleChiaro) "[\"chiaro\"]" else "[\"scuro\"]"
            }
            voce(c, File(dir, "luma.json"), "luma", Stile.lumaNelleSchermate(c).toString()) { t ->
                if (t != "true" && t != "false") return@voce null
                Stile.impostaLumaNelleSchermate(c, t == "true"); t
            }
        } catch (e: IOException) { /* si riprova la prossima volta */ }
    }

    /** Appunti tra i dispositivi: solo col tasto, stesso file del computer (appunti_condivisi.py). */
    private fun fileAppunti(c: Context) = File(File(Cartella.radice(c), "Impostazioni"), "appunti.json")

    fun mandaAppunti(c: Context, testo: String, da: String): Boolean {
        if (testo.isBlank() || testo.length > 100_000 || !Cartella.permesso(c)) return false
        return try {
            val f = fileAppunti(c); f.parentFile?.mkdirs()
            f.writeText(JSONObject().put("testo", testo).put("da", da).put("quando", System.currentTimeMillis() / 1000).toString())
            true
        } catch (e: IOException) { false }
    }

    fun prendiAppunti(c: Context): String? = try {
        JSONObject(fileAppunti(c).readText()).getString("testo").ifEmpty { null }
    } catch (e: IOException) { null } catch (e: JSONException) { null }

    /** true = chiaro, false = scuro, null = non si capisce. */
    fun quale(testo: String, adesso: String = ora()): Boolean? {
        val v = Regex("\"([^\"]*)\"").findAll(testo).map { it.groupValues[1] }.toList()
        return when {
            v.firstOrNull() == "chiaro" -> true
            v.firstOrNull() == "scuro" -> false
            v.size == 3 && v[0] == "auto" ->
                if (v[1] <= v[2]) adesso >= v[1] && adesso < v[2] else !(adesso >= v[2] && adesso < v[1])
            else -> null
        }
    }

    private fun ora(): String = Calendar.getInstance().let { String.format("%02d%02d", it.get(Calendar.HOUR_OF_DAY), it.get(Calendar.MINUTE)) }

    /** Cambiata qui: si scrive. Altrimenti si applica quella arrivata. `applica` restituisce il valore di adesso, o null. */
    private fun voce(c: Context, f: File, nome: String, qui: String, applica: (String) -> String?) {
        val memoria = c.getSharedPreferences("sofios", Context.MODE_PRIVATE)
        val visto = memoria.getString("visto_$nome", null)
        val fuori = if (f.exists()) f.readText().trim() else null
        var nuovo = qui
        if (visto != null && qui != visto) f.writeText(qui)
        else if (fuori != null && fuori != qui) nuovo = applica(fuori) ?: qui
        else if (fuori == null) f.writeText(qui)
        memoria.edit().putString("visto_$nome", nuovo).apply()
    }
}
