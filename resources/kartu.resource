*** Settings ***
# Keyword user untuk kartu builder (tahap 1.5).
# Generik: URL/endpoint/data datang dari field kartu; password datang dari
# referensi env (%{NAMA}) sehingga secret tidak pernah masuk file .robot.
Library    SecretStore.py
Library    DatabaseLibrary

*** Keywords ***
Login Ke API
    [Arguments]    ${url}    ${endpoint}    ${email}    ${password}
    Login Api Dan Simpan Token    ${url}    ${endpoint}    ${email}    ${password}
    ${t}=    Ambil Secret    token
    RETURN    ${t}

Kirim Data Ke API
    [Documentation]    Method POST/PATCH/DELETE. Payload ${None} = tanpa body (DELETE).
    ...    Mengembalikan ID data (field 'id' pada respons).
    [Arguments]    ${url}    ${endpoint}    ${payload}    ${method}
    ${expected}=    Set Variable If    '${method}' == 'POST'    ${201}    ${200}
    ${resp}=    Request Json Dengan Token    ${method}    ${url}    ${endpoint}    ${payload}    expected_status=${expected}
    ${id}=    Set Variable    ${resp}[json][data][id]
    RETURN    ${id}

Buka Database
    [Documentation]    Path database relatif terhadap root repo (folder induk resources/).
    [Arguments]    ${db_rel}
    ${db}=    Evaluate    (__import__('pathlib').Path(r'${CURDIR}').resolve().parent / r'${db_rel}').resolve()
    Connect To Database    sqlite3    ${db}

Cek Nilai Di Database
    [Documentation]    Baca satu kolom untuk satu id (parameter aman, dibungkus list).
    ...    Mengembalikan nilai baris pertama.
    [Arguments]    ${tabel}    ${kolom}    ${kunci}
    ${params}=    Create List    ${kunci}
    ${rows}=    Query    SELECT ${kolom} FROM ${tabel} WHERE id = ?    parameters=${params}
    RETURN    ${rows}[0][0]
