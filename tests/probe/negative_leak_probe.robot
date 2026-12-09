# =====================================================================
# OneFlow QA — Tahap 0.5 (UJI NEGATIF — sengaja bocor)
# Suite ini SENGAJA menuliskan canary (secret palsu dari env) ke log dan
# console. secret_leak_check.py WAJIB mendeteksinya (exit 1).
# Jalankan dengan outputdir TERPISAH, mis.:
#   robot --outputdir results/negative_probe tests/examples/negative_leak_probe.robot
# Direktori negative_probe dikecualikan dari pemindaian run yang bersih.
# =====================================================================

*** Settings ***
Library           ${CURDIR}${/}..${/}..${/}resources${/}secret_store.py
Variables         ${CURDIR}${/}..${/}..${/}env${/}loader.py    examples    staging
Test Tags         negative    probe

*** Test Cases ***
Sengaja Membocorkan Canary Ke Log
    Log    CANARY-DI-LOG: ${EXAMPLES_CANARY}

Sengaja Membocorkan Canary Ke Console
    Log To Console    CANARY-DI-CONSOLE: ${EXAMPLES_CANARY}

Sengaja Membocorkan Canary URL-Encoded Ke Log
    ${encoded}=    Evaluate    __import__('urllib.parse', fromlist=['quote_plus']).quote_plus(r'${EXAMPLES_CANARY}')
    Log    CANARY-ENCODED: ${encoded}
