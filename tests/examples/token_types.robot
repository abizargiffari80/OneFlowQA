# =====================================================================
# OneFlow QA - Tahap 0.5
# Uji penerusan token antar-step tanpa muncul di log:
#   - token JWT dan token OPAQUE (non-JWT) dari app contoh
#   - token dilewatkan sebagai variabel (dibungkus listener) DAN
#     lewat memori library (alias)
#   - nilai URL-encoded token ditulis ke log dengan sengaja (uji listener)
# =====================================================================

*** Settings ***
Library           ${CURDIR}${/}..${/}..${/}resources${/}SecretStore.py
Resource          ${CURDIR}${/}..${/}..${/}resources${/}examples.resource
Variables         ${CURDIR}${/}..${/}..${/}env${/}loader.py    examples    staging
Suite Teardown    Rapikan Token Saja
Test Tags         examples    token

*** Keywords ***
Rapikan Token Saja
    Run Keyword And Ignore Error    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_RESET}    expected_status=200
    Hapus Semua Secret

*** Test Cases ***
Token JWT Diteruskan Antar Step
    Tunggu App Siap    ${EXAMPLES_API_URL}
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ...    mode=jwt
    ${token}=    Ambil Secret    token
    Should Start With    ${token}    eyJ
    ${body}=    Create Dictionary    product=Uji Token JWT    quantity=1
    ${resp}=    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ORDERS}    ${body}
    Should Be Equal    ${resp}[json][data][status]    CREATED

Token Opaque Non-JWT Juga Berfungsi
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ...    mode=opaque    alias=opaque
    ${token}=    Ambil Secret    opaque
    Should Not Start With    ${token}    eyJ
    ${body}=    Create Dictionary    product=Uji Token Opaque    quantity=1
    ${resp}=    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ORDERS}    ${body}    alias=opaque
    Should Be Equal    ${resp}[json][data][status]    CREATED

Token JWT Muncul Di Log Harus Tersamarkan
    [Documentation]    JWT terbukti URL-safe (quote/quote_plus tidak
    ...    mengubahnya), jadi bentuknya hanya satu. Echo server mengembalikan
    ...    nilai ter-decode; keyword probe menuliskannya ke log dengan
    ...    SENGAJA - listener wajib menyamarkannya (token runtime terdaftar).
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ...    mode=jwt
    ${token}=    Ambil Secret    token
    Should Start With    ${token}    eyJ
    ${encoded}=    Evaluate    __import__('urllib.parse', fromlist=['quote_plus']).quote_plus($token)
    Should Be Equal    ${encoded}    ${token}
    ...    msg=JWT harus URL-safe: encoding tidak mengubah nilai
    ${resp}=    Get Json Publik    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ECHO}?q=${encoded}
    Should Be Equal    ${resp}[json][query]    ${token}
    Log Respons Dengan Sengaja    ${resp}

Nilai URL-Encoded Secret Berkarakter Khusus Tersamarkan
    [Documentation]    Secret dengan karakter khusus punya varian URL-encoded
    ...    yang BERBEDA dari nilai mentahnya; keduanya ditulis ke log dengan
    ...    SENGAJA dan keduanya wajib tersamarkan.
    Simpan Secret    khusus    ${EXAMPLES_URL_SECRET}
    ${plain}=    Ambil Secret    khusus
    ${encoded}=    Evaluate    __import__('urllib.parse', fromlist=['quote_plus']).quote_plus($plain)
    Should Contain    ${encoded}    %40
    Should Contain    ${encoded}    %23
    Log    ENCODED-DELIBERATE: ${encoded}
    ${resp}=    Get Json Publik    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ECHO}?q=${encoded}
    Should Be Equal    ${resp}[json][query]    ${plain}
    Log Respons Dengan Sengaja    ${resp}
