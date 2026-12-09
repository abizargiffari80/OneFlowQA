*** Settings ***
Documentation    Dibuat dengan OneFlow Studio.
Library    Browser
Variables     env/loader.py    examples    staging
Library       resources/SecretStore.py
Resource      resources/kartu.resource
Library       DatabaseLibrary

*** Test Cases ***
Test Baru
    [Documentation]    Kerangka awal - lengkapi kartu di builder.

    # kartu: login-api
    # draf: {}
# kartu: keyword
    # draf: {"keyword":"","assign":"","args_csv":""}
# kartu: buka-halaman
    # draf: {"base":"@chip:1","path":"","browser":""}
