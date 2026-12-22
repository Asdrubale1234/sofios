package it.sofilabs.sofios.cassaforte

import java.net.URI
import java.net.URLDecoder
import java.net.URLEncoder
import java.nio.ByteBuffer
import java.util.Locale
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/**
 * Importazione da CSV, codici a 6 cifre (RFC 6238) e controllo delle password, con le stesse regole del computer
 * (cassaforte_extra.py). Kotlin puro, senza Android: si collauda sul computer.
 */
object Extra {

    // ---------- siti (come cassaforte_ponte.py) ----------

    fun sito(u: String): String {
        val t = u.trim()
        if (t.isEmpty()) return ""
        val host = try { URI(if ("://" in t) t else "https://$t").host ?: "" } catch (e: Exception) { "" }
        return host.lowercase(Locale.ROOT).trimEnd('.').removePrefix("www.")
    }

    /** La voce vale per la pagina se è lo stesso sito o un suo sottodominio (mai il contrario, mai un sito simile). */
    fun stessoSito(pagina: String, voce: String): Boolean {
        val a = sito(pagina); val b = sito(voce)
        return a.isNotEmpty() && b.isNotEmpty() && (a == b || a.endsWith(".$b"))
    }

    // ---------- salvataggio dalle altre app ----------

    /** La voce da aggiornare: stesso sito (o stessa app) e stesso utente. Senza utente, solo se per quel posto ce n'è una sola. */
    fun voceDaAggiornare(voci: List<Voce>, dominio: String, pacchetto: String, utente: String): Voce? {
        val qui = voci.filter { if (dominio.isNotEmpty()) stessoSito(dominio, it.sito) else it.sito == "androidapp://$pacchetto" }
        return if (utente.isEmpty()) qui.singleOrNull() else qui.firstOrNull { it.utente == utente }
    }

    /** Scrive il file con una copia di sicurezza (.bak): se qualcosa va storto resta quello di prima. */
    fun scriviSicuro(file: java.io.File, dati: ByteArray) {
        val tmp = java.io.File(file.path + ".tmp")
        java.io.FileOutputStream(tmp).use { it.write(dati); it.flush(); it.fd.sync() }
        if (file.exists()) file.copyTo(java.io.File(file.path + ".bak"), overwrite = true)
        if (!tmp.renameTo(file)) throw java.io.IOException("rename")
    }

    // ---------- importazione ----------

    class Riga(val titolo: String, val url: String, val utente: String, val password: String, val note: String, val otp: String)
    class Esito(val aggiunte: Int, val giaPresenti: Int, val senzaPassword: Int)

    private fun tabella(testo: String): List<List<String>> {
        val righe = ArrayList<List<String>>()
        var riga = ArrayList<String>()
        val c = StringBuilder()
        var virgolette = false
        var i = 0
        while (i < testo.length) {
            val x = testo[i]
            if (virgolette) {
                if (x == '"' && i + 1 < testo.length && testo[i + 1] == '"') { c.append('"'); i++ }
                else if (x == '"') virgolette = false
                else c.append(x)
            } else when (x) {
                '"' -> virgolette = true
                ',' -> { riga.add(c.toString()); c.setLength(0) }
                '\r' -> {}
                '\n' -> { riga.add(c.toString()); c.setLength(0); righe.add(riga); riga = ArrayList() }
                else -> c.append(x)
            }
            i++
        }
        if (c.isNotEmpty() || riga.isNotEmpty()) { riga.add(c.toString()); righe.add(riga) }
        return righe
    }

    /** File esportato da iPhone/Mac, Chrome, Firefox o Bitwarden. IllegalArgumentException se non è un file di password. */
    fun leggiCsv(testo: String): List<Riga> {
        val t = tabella(testo.removePrefix("\uFEFF"))
        require(t.isNotEmpty()) { "vuoto" }
        val nomi = t[0].map { it.trim().lowercase(Locale.ROOT) }
        fun col(vararg alt: String) = alt.map { nomi.indexOf(it) }.firstOrNull { it >= 0 } ?: -1
        val titolo = col("title", "name"); val url = col("url", "login_uri", "website")
        val utente = col("username", "login_username"); val pw = col("password", "login_password")
        val note = col("notes", "note"); val otp = col("otpauth", "login_totp")
        require(pw >= 0 && (url >= 0 || titolo >= 0)) { "non è un file di password" }
        return t.drop(1).filter { r -> r.any { it.isNotEmpty() } }.map { r ->
            fun v(i: Int) = if (i >= 0) r.getOrElse(i) { "" } else ""
            Riga(v(titolo), v(url), v(utente), v(pw), v(note), v(otp))
        }
    }

    fun importa(k: Kdbx, righe: List<Riga>): Esito {
        fun chiave(url: String, titolo: String, utente: String, pw: String) =
            listOf(sito(url).ifEmpty { titolo.trim().lowercase(Locale.ROOT) }, utente, pw)
        val presenti = k.voci().map { chiave(it.sito, it.titolo, it.utente, it.password) }.toHashSet()
        var agg = 0; var doppie = 0; var vuote = 0
        for (r in righe) {
            if (r.password.isEmpty()) { vuote++; continue }
            val titolo = r.titolo.trim().ifEmpty { sito(r.url) }.ifEmpty { "Senza nome" }.take(80)
            if (!presenti.add(chiave(r.url, titolo, r.utente, r.password))) { doppie++; continue }
            k.aggiungi(titolo, r.utente, r.password, r.url, r.note, otpUri(r.otp, titolo) ?: "")
            agg++
        }
        return Esito(agg, doppie, vuote)
    }

    // ---------- codici a 6 cifre ----------

    private class Parametri(val chiave: ByteArray, val cifre: Int, val periodo: Int, val alg: String)

    private fun base32(testo: String): ByteArray? {
        val alfabeto = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
        val out = java.io.ByteArrayOutputStream()
        var buffer = 0; var bit = 0
        for (c in testo) {
            val v = alfabeto.indexOf(c)
            if (v < 0) return null
            buffer = ((buffer shl 5) or v) and 0xFFFF; bit += 5
            if (bit >= 8) { bit -= 8; out.write((buffer shr bit) and 0xFF) }
        }
        return out.toByteArray()
    }

    private fun pulita(chiave: String) = chiave.replace(" ", "").replace("-", "").uppercase(Locale.ROOT).trimEnd('=')

    private fun parametri(testo: String): Parametri? {
        var t = testo.trim()
        var cifre = "6"; var periodo = "30"; var alg = "SHA1"
        if (t.lowercase(Locale.ROOT).startsWith("otpauth://")) {
            if (!t.lowercase(Locale.ROOT).startsWith("otpauth://totp/")) return null
            val q = HashMap<String, String>()
            for (p in t.substringAfter('?', "").split('&')) {
                val v = try { URLDecoder.decode(p.substringAfter('=', ""), "UTF-8") } catch (e: IllegalArgumentException) { return null }
                q[p.substringBefore('=').lowercase(Locale.ROOT)] = v
            }
            t = q["secret"] ?: ""; cifre = q["digits"] ?: cifre; periodo = q["period"] ?: periodo; alg = q["algorithm"] ?: alg
        }
        val k = base32(pulita(t)) ?: return null
        val c = cifre.toIntOrNull() ?: return null
        val p = periodo.toIntOrNull() ?: return null
        val a = alg.uppercase(Locale.ROOT)
        if (k.isEmpty() || c !in 6..8 || p < 5 || a !in listOf("SHA1", "SHA256", "SHA512")) return null
        return Parametri(k, c, p, a)
    }

    /** Il testo da salvare (formato otpauth, lo leggono anche le altre app KeePass); null se la chiave non è valida. */
    fun otpUri(testo: String, titolo: String): String? {
        if (parametri(testo) == null) return null
        val t = testo.trim()
        if (t.lowercase(Locale.ROOT).startsWith("otpauth://")) return t
        val nome = URLEncoder.encode(titolo.ifEmpty { "SofiOS" }, "UTF-8").replace("+", "%20")
        return "otpauth://totp/$nome?secret=${pulita(t)}"
    }

    /** Codice e secondi che restano, oppure null. */
    fun codice(testo: String, adessoSecondi: Long = System.currentTimeMillis() / 1000): Pair<String, Int>? {
        val p = parametri(testo) ?: return null
        val mac = Mac.getInstance("Hmac${p.alg}")
        mac.init(SecretKeySpec(p.chiave, "Hmac${p.alg}"))
        val m = mac.doFinal(ByteBuffer.allocate(8).putLong(adessoSecondi / p.periodo).array())
        val i = m[m.size - 1].toInt() and 15
        var mod = 1L
        repeat(p.cifre) { mod *= 10 }
        val n = (ByteBuffer.wrap(m, i, 4).int.toLong() and 0x7fffffffL) % mod
        return n.toString().padStart(p.cifre, '0') to (p.periodo - (adessoSecondi % p.periodo)).toInt()
    }

    // ---------- password deboli o ripetute ----------

    private val COMUNI = setOf("password", "password1", "123456", "1234567", "12345678", "123456789", "1234567890",
        "qwerty", "qwertyuiop", "11111111", "00000000", "abc12345", "iloveyou", "admin123", "ciaociao", "juventus",
        "forzamilan", "amoremio")

    fun debole(pw: String, utente: String = ""): Boolean {
        if (pw.isEmpty()) return false
        val classi = listOf(pw.any { it.isLowerCase() }, pw.any { it.isUpperCase() }, pw.any { it.isDigit() },
            pw.any { !it.isLetterOrDigit() }).count { it }
        val nome = utente.substringBefore('@').lowercase(Locale.ROOT)
        val basso = pw.lowercase(Locale.ROOT)
        return pw.length < 10 || basso in COMUNI || pw.toSet().size < 5 || (pw.length < 14 && classi < 2) ||
            (nome.length >= 4 && nome in basso)
    }

    /** Frasi di avviso, solo per le voci con un problema (per codice della voce). */
    fun avvisi(voci: List<Voce>): Map<String, List<String>> {
        val perPw = voci.filter { it.password.isNotEmpty() }.groupBy { it.password }
        val out = HashMap<String, List<String>>()
        for (v in voci) {
            val frasi = ArrayList<String>()
            if (debole(v.password, v.utente)) frasi.add("Password debole: conviene cambiarla.")
            val altre = (perPw[v.password] ?: emptyList()).filter { it.id != v.id }.map { it.titolo.ifEmpty { "(senza nome)" } }
            if (altre.isNotEmpty()) frasi.add("Password usata anche in: " + altre.take(3).joinToString(", ") + (if (altre.size > 3) "…" else ""))
            if (frasi.isNotEmpty()) out[v.id] = frasi
        }
        return out
    }
}
