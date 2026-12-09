# Probe TANPA library SecretStore (P0/P1) - jalur nilai polos via Evaluate.
# P0 (tanpa --listener): PLAIN/ENCODED diharapkan BOCOR (bukti kebutuhan).
# P1 (dengan --listener): semua tersamarkan.
*** Settings ***
Variables    ${CURDIR}${/}..${/}..${/}env${/}loader.py    examples    staging

*** Test Cases ***
Probe Secret Ke Log
    Log    SECRET-WRAPPER: ${EXAMPLES_URL_SECRET}
    ${raw}=    Evaluate    $EXAMPLES_URL_SECRET.value
    Log    RAW-VALUE: ${raw}
    ${encoded}=    Evaluate    __import__('urllib.parse', fromlist=['quote_plus']).quote_plus($raw)
    Log    ENCODED-STRING: ${encoded}
