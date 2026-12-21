package it.sofilabs.sofios

import android.app.Activity
import android.content.Context
import android.hardware.biometrics.BiometricPrompt
import android.os.Build
import android.os.CancellationSignal
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Sblocco con l'impronta (Android 9 in su). La password principale resta sul dispositivo, cifrata con una chiave
 * custodita dal chip di sicurezza, che si può usare solo dopo aver appoggiato il dito. Se si aggiunge un'impronta
 * nuova al dispositivo la chiave non vale più e si torna a scrivere la password.
 */
object Impronta {
    private const val CHIAVE = "sofios_cassaforte_impronta"
    private const val PREF = "cassaforte_impronta"
    private const val TRASFORMAZIONE = "AES/GCM/NoPadding"

    fun disponibile(c: Context): Boolean = Build.VERSION.SDK_INT >= 28 &&
        c.packageManager.hasSystemFeature(android.content.pm.PackageManager.FEATURE_FINGERPRINT)

    private fun pref(c: Context) = c.getSharedPreferences(PREF, Context.MODE_PRIVATE)

    fun attiva(c: Context): Boolean = disponibile(c) && pref(c).contains("dati")

    fun spegni(c: Context) {
        pref(c).edit().clear().apply()
        try { KeyStore.getInstance("AndroidKeyStore").apply { load(null) }.deleteEntry(CHIAVE) } catch (e: Exception) { }
    }

    private fun nuovaChiave(): SecretKey {
        val g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        g.init(KeyGenParameterSpec.Builder(CHIAVE, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setUserAuthenticationRequired(true).setInvalidatedByBiometricEnrollment(true).build())
        return g.generateKey()
    }

    private fun chiaveSalvata(): SecretKey? =
        KeyStore.getInstance("AndroidKeyStore").apply { load(null) }.getKey(CHIAVE, null) as SecretKey?

    private fun chiedi(a: Activity, titolo: String, cifrario: Cipher, fatto: (Cipher?) -> Unit) {
        if (Build.VERSION.SDK_INT < 28) { fatto(null); return }
        val esecutore = a.mainExecutor
        BiometricPrompt.Builder(a).setTitle(titolo)
            .setNegativeButton("Usa la password", esecutore) { _, _ -> fatto(null) }
            .build()
            .authenticate(BiometricPrompt.CryptoObject(cifrario), CancellationSignal(), esecutore,
                object : BiometricPrompt.AuthenticationCallback() {
                    override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult?) { fatto(r?.cryptoObject?.cipher) }
                    override fun onAuthenticationError(codice: Int, testo: CharSequence?) { fatto(null) }
                })
    }

    /** Attiva lo sblocco con l'impronta per questa password. */
    fun salva(a: Activity, password: String, fatto: (Boolean) -> Unit) {
        val cifrario = try {
            spegni(a)
            Cipher.getInstance(TRASFORMAZIONE).apply { init(Cipher.ENCRYPT_MODE, nuovaChiave()) }
        } catch (e: Exception) { fatto(false); return }      // per esempio: nessuna impronta registrata
        chiedi(a, "Attiva lo sblocco con l'impronta", cifrario) { c ->
            if (c == null) { fatto(false) } else {
                try {
                    val dati = c.doFinal(password.toByteArray(Charsets.UTF_8))
                    pref(a).edit().putString("dati", Base64.encodeToString(dati, Base64.NO_WRAP))
                        .putString("iv", Base64.encodeToString(c.iv, Base64.NO_WRAP)).apply()
                    fatto(true)
                } catch (e: Exception) { fatto(false) }
            }
        }
    }

    /** La password principale, dopo l'impronta. null se si annulla o la chiave non vale più. */
    fun leggi(a: Activity, fatto: (String?) -> Unit) {
        val cifrario: Cipher
        val dati: ByteArray
        try {
            dati = Base64.decode(pref(a).getString("dati", null)!!, Base64.NO_WRAP)
            val iv = Base64.decode(pref(a).getString("iv", null)!!, Base64.NO_WRAP)
            cifrario = Cipher.getInstance(TRASFORMAZIONE).apply { init(Cipher.DECRYPT_MODE, chiaveSalvata()!!, GCMParameterSpec(128, iv)) }
        } catch (e: Exception) { spegni(a); fatto(null); return }
        chiedi(a, "Sblocca la Cassaforte", cifrario) { c ->
            fatto(if (c == null) null else try { String(c.doFinal(dati), Charsets.UTF_8) } catch (e: Exception) { null })
        }
    }
}
