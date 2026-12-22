package it.sofilabs.sofios.cassaforte

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class ExtraTest {
    // chiave di prova dello standard RFC 6238 ("12345678901234567890" in base32)
    private val chiave = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"

    @Test fun codiciDelloStandard() {
        assertEquals("94287082", Extra.codice("otpauth://totp/x?secret=$chiave&digits=8", 59)!!.first)
        assertEquals("287082", Extra.codice(chiave, 59)!!.first)
        assertNull(Extra.otpUri("non valida!", "x"))
    }

    @Test fun importaSenzaDoppioni() {
        val csv = "Title,URL,Username,Password,Notes,OTPAuth\nPosta,https://mail.esempio.it,mario,Qwerty12,\"riga 1\nriga 2\",$chiave\nVuota,https://x.it,a,,,\n"
        val k = Kdbx.crea("prova-lunga-1")
        val primo = Extra.importa(k, Extra.leggiCsv(csv))
        assertEquals(1, primo.aggiunte); assertEquals(1, primo.senzaPassword)
        assertEquals(1, Extra.importa(k, Extra.leggiCsv(csv)).giaPresenti)
        val v = Kdbx.apri(k.salva(), "prova-lunga-1").voci().single()
        assertEquals("riga 1\nriga 2", v.note)
        assertTrue(v.otp.startsWith("otpauth://"))
        assertThrows(IllegalArgumentException::class.java) { Extra.leggiCsv("a,b\n1,2\n") }
    }

    @Test fun cambiaPasswordPrincipale() {
        val k = Kdbx.crea("prova-lunga-1")
        assertTrue(k.passwordGiusta("prova-lunga-1")); assertFalse(k.passwordGiusta("altra-password"))
        k.cambiaPassword("nuova-lunga-2")
        val dati = k.salva()
        Kdbx.apri(dati, "nuova-lunga-2")
        assertThrows(PasswordSbagliata::class.java) { Kdbx.apri(dati, "prova-lunga-1") }
    }

    @Test fun sitiSimiliNonValgono() {
        assertTrue(Extra.stessoSito("accedi.esempio.it", "https://www.esempio.it/x"))
        assertFalse(Extra.stessoSito("esempio.it.truffa.com", "https://esempio.it"))
        assertFalse(Extra.stessoSito("esempio.it", "https://accedi.esempio.it"))
    }

    @Test fun voceDaAggiornareDalleAltreApp() {
        val a = Voce("1", "Negozio", "anna", "x", "https://negozio.example", "")
        val b = Voce("2", "Negozio", "bruno", "y", "https://negozio.example", "")
        val c = Voce("3", "App", "anna", "z", "androidapp://it.esempio", "")
        val voci = listOf(a, b, c)
        assertEquals("2", Extra.voceDaAggiornare(voci, "www.negozio.example", "com.android.chrome", "bruno")?.id)
        assertNull(Extra.voceDaAggiornare(voci, "negozio.example", "com.android.chrome", "carla"))
        assertNull(Extra.voceDaAggiornare(voci, "negozio.example", "com.android.chrome", ""))
        assertNull(Extra.voceDaAggiornare(voci, "altronegozio.example", "com.android.chrome", "anna"))
        assertEquals("3", Extra.voceDaAggiornare(voci, "", "it.esempio", "")?.id)
    }
}

