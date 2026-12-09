# =====================================================================
# OneFlow QA - Tahap 1 pra-syarat A4
# Keyword API generik: method apa pun, jenis auth dari config,
# lokasi token dari config. Tidak terikat aplikasi contoh.
# =====================================================================

*** Settings ***
Library           ${CURDIR}${/}..${/}..${/}resources${/}SecretStore.py
Resource          ${CURDIR}${/}..${/}..${/}resources${/}examples.resource
Variables         ${CURDIR}${/}..${/}..${/}env${/}loader.py    examples    staging
Suite Setup       Atur Auth Dari Config
Suite Teardown    Rapikan Genericity
Test Tags         examples    api    genericity

*** Keywords ***
Atur Auth Dari Config
    Tunggu App Siap    ${EXAMPLES_API_URL}
    Atur Auth
    ...    style=${EXAMPLES_AUTH_STYLE}
    ...    header=${EXAMPLES_AUTH_HEADER}
    ...    query_param=${EXAMPLES_AUTH_QUERY_PARAM}

Rapikan Genericity
    Run Keyword And Ignore Error    Atur Auth    style=bearer    header=Authorization
    Run Keyword And Ignore Error    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_RESET}    expected_status=200
    Hapus Semua Secret

*** Test Cases ***
Method PATCH Dan GET Lewat Keyword Generik
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ${body}=    Create Dictionary    product=Uji PATCH    quantity=1
    ${created}=    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ORDERS}    ${body}
    ${order_id}=    Set Variable    ${created}[json][data][id]
    ${patch}=    Create Dictionary    status=DIPROSES
    ${resp}=    Request Json Dengan Token    PATCH    ${EXAMPLES_API_URL}    /orders/${order_id}    ${patch}
    Should Be Equal    ${resp}[json][data][status]    DIPROSES
    ${get}=    Request Json Dengan Token    GET    ${EXAMPLES_API_URL}    /orders/${order_id}
    Should Be Equal    ${get}[json][data][status]    DIPROSES

Lokasi Token Dari Config
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN_ALT}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ...    token_location=result.token
    ${body}=    Create Dictionary    product=Uji Lokasi Token    quantity=1
    ${resp}=    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ORDERS}    ${body}
    Should Be Equal    ${resp}[json][data][status]    CREATED

Auth Header Kustom
    Atur Auth    style=header    header=X-Auth-Token
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ${body}=    Create Dictionary    product=Uji Header Kustom    quantity=1
    ${resp}=    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ORDERS}    ${body}
    Should Be Equal    ${resp}[json][data][status]    CREATED

Auth Query Param
    Atur Auth    style=query    query_param=${EXAMPLES_AUTH_QUERY_PARAM}
    Login Api Dan Simpan Token
    ...    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_LOGIN}
    ...    ${EXAMPLES_DEMO_EMAIL}    ${EXAMPLES_DEMO_PASSWORD}
    ${body}=    Create Dictionary    product=Uji Query Auth    quantity=1
    ${resp}=    Request Json Dengan Token    POST    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_ORDERS}    ${body}    expected_status=201
    Should Be Equal    ${resp}[json][data][status]    CREATED
