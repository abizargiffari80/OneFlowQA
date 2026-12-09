*** Settings ***
Documentation     Fixture round-trip tahap 0.5: IF, FOR, komentar, baris lanjutan.
Library           Collections

*** Variables ***
@{FRUIT}          apel    jeruk    mangga
${THRESHOLD}      ${10}
# Komentar di tabel Variables

*** Test Cases ***
Alur Dengan If Dan For
    [Documentation]    Test dengan struktur kontrol dan komentar di dalamnya.
    # Komentar sebelum FOR
    FOR    ${buah}    IN    @{FRUIT}
        Log    Buah: ${buah}
        # Komentar di dalam FOR
    END
    ${jumlah}=    Get Length    ${FRUIT}
    IF    ${jumlah} > ${THRESHOLD}
        Log    Banyak sekali buah
    ELSE
        Log    Jumlah buah pas
    END
    Log    Baris dengan lanjutan    argumen satu
    ...    argumen dua
    ...    argumen tiga

Satu Lagi Test
    # Komentar di awal test kedua
    Log    Halo dari test kedua
    Keyword Dengan Lanjutan    A    B

*** Keywords ***
Keyword Dengan Lanjutan
    [Documentation]    Keyword dengan baris lanjutan dan RETURN.
    [Arguments]    ${satu}    ${dua}
    Log Many    ${satu}
    ...    ${dua}
    # Komentar di dalam keyword
    ${gabung}=    Catenate    SEPARATOR=-    ${satu}    ${dua}
    RETURN    ${gabung}
