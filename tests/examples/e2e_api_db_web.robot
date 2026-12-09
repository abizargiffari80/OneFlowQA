# =====================================================================
# OneFlow QA — Tahap 0.5
# E2E generik terhadap aplikasi contoh (examples/app): login API ->
# buat order -> verifikasi SQLite -> cek halaman web -> cleanup.
# Hanya keyword generik; tidak ada Python khusus project.
#
# Jalankan (app contoh harus hidup: powershell -File examples\start_app.ps1):
#   robot --outputdir results/examples tests/examples
# =====================================================================

*** Settings ***
Library           DatabaseLibrary
Library           Browser
Library           ${CURDIR}${/}..${/}..${/}resources${/}SecretStore.py
Resource          ${CURDIR}${/}..${/}..${/}resources${/}examples.resource
Variables         ${CURDIR}${/}..${/}..${/}env${/}loader.py    examples    staging
Suite Teardown    Rapikan Semua
Test Tags         examples    e2e

*** Test Cases ***
01 Login API Dan Simpan Token
    Tunggu App Siap    ${EXAMPLES_API_URL}
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}
    ...    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}
    ...    ${EXAMPLES_DEMO_PASSWORD}
    ${t}=    Ambil Secret    token
    Should Not Be Empty    ${t}

02 Buat Order Via API
    ${body}=    Create Dictionary    product=OneFlow Backpack    quantity=2
    ${resp}=    Post Json Dengan Token
    ...    ${EXAMPLES_API_URL}
    ...    ${EXAMPLES_ENDPOINT_ORDERS}
    ...    ${body}
    Set Suite Variable    ${ORDER_ID}    ${resp}[json][data][id]
    Should Be Equal    ${resp}[json][data][status]    CREATED
    Log    Order dibuat: ${ORDER_ID}

03 Verifikasi Order Di Database
    ${db}=    Path DB Absolut
    Connect To Database    ${EXAMPLES_DB_API_MODULE}    ${db}
    # Retry kecil: API dan penulisan DB bisa berbeda sedikit waktu commit-nya.
    Wait Until Keyword Succeeds    5x    2s    Verifikasi Order Di Database    ${ORDER_ID}

04 Cek Web Halaman Order
    New Browser    ${EXAMPLES_BROWSER}    headless=True
    Set Browser Timeout    ${EXAMPLES_BROWSER_TIMEOUT}
    New Page    ${EXAMPLES_API_URL}/orders/${ORDER_ID}/page
    Wait For Elements State    ${EXAMPLES_SEL_ORDER_STATUS}    visible    timeout=${EXAMPLES_BROWSER_TIMEOUT}
    ${status}=    Get Text    ${EXAMPLES_SEL_ORDER_STATUS}
    Should Be Equal    ${status}    CREATED
    ${oid}=    Get Text    ${EXAMPLES_SEL_ORDER_ID}
    Should Be Equal    ${oid}    ${ORDER_ID}
    Take Screenshot    examples-order-page
