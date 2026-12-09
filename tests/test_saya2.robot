*** Settings ***
Documentation    Dibuat dengan OneFlow Studio.
Variables     env/loader.py    examples    staging
Library       resources/SecretStore.py
Resource      resources/kartu.resource
Library       DatabaseLibrary

*** Test Cases ***
Test Baru
    [Documentation]    Kerangka awal - lengkapi kartu di builder.

# kartu: login-api
    # draf: {"url":""}
