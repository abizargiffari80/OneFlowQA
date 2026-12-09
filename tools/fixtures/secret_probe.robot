# Probe redaksi untuk run DI LUAR tests/ (tahap 1 pra-syarat A1).
# Dua jalur kebocoran yang diuji:
#   1. Variabel ber-tipe Secret dari variablefile -> RF menyamarkan native
#      (<secret>) walau tanpa listener.
#   2. String polos (hasil Simpan/Ambil Secret) + varian URL-encoded ->
#      HANYA tersamarkan bila listener terpasang. Inilah alasan studio wajib
#      selalu memasang listener sendiri.
*** Settings ***
Library    ${CURDIR}${/}..${/}..${/}resources${/}SecretStore.py
Variables    ${CURDIR}${/}..${/}..${/}env${/}loader.py    examples    staging

*** Test Cases ***
Probe Secret Ke Log
    Log    SECRET-WRAPPER: ${EXAMPLES_URL_SECRET}
    Simpan Secret    probe    ${EXAMPLES_URL_SECRET}
    ${plain}=    Ambil Secret    probe
    Log    PLAIN-STRING: ${plain}
    ${encoded}=    Evaluate    __import__('urllib.parse', fromlist=['quote_plus']).quote_plus($plain)
    Log    ENCODED-STRING: ${encoded}
