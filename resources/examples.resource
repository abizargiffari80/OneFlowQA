*** Settings ***
Library    Browser
Library    DatabaseLibrary
Library    Collections

# Keyword generik untuk aplikasi contoh — semua nilai dari config/env.

*** Keywords ***
Path DB Absolut
    [Documentation]    Path file SQLite absolut. PERHATIAN: ${CURDIR} di dalam
    ...    file resource = folder resource (resources/), jadi .parent = root repo.
    ${abs}=    Evaluate    (__import__('pathlib').Path(r'${CURDIR}').resolve().parent / r'${EXAMPLES_DB_PATH_REL}').resolve()
    RETURN    ${abs}

Verifikasi Order Di Database
    [Documentation]    Query berparameter; tabel & placeholder dari config.
    [Arguments]    ${order_id}
    ${params}=    Create List    ${order_id}
    ${rows}=    Query
    ...    SELECT status, product FROM ${EXAMPLES_DB_TABLE_ORDERS} WHERE id = ${EXAMPLES_DB_PLACEHOLDER}
    ...    parameters=${params}
    Length Should Be    ${rows}    1
    Should Be Equal As Strings    ${rows}[0][0]    CREATED

Rapikan Semua
    [Documentation]    Teardown: cleanup order uji via API, tutup browser & DB, kosongkan memori secret.
    Run Keyword And Ignore Error    Post Json Dengan Token    ${EXAMPLES_API_URL}    ${EXAMPLES_ENDPOINT_RESET}    expected_status=200
    Run Keyword And Ignore Error    Close Browser
    Run Keyword And Ignore Error    Disconnect From Database
    Run Keyword And Ignore Error    Hapus Semua Secret
