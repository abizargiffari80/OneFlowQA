*** Settings ***
Documentation    Dibuat dengan OneFlow Studio.
Resource    kartu.resource
Library    DatabaseLibrary
Library    Browser
Variables     env/loader.py    examples    staging
Library       resources/SecretStore.py
Resource      resources/kartu.resource

*** Test Cases ***
Test Baru
    [Documentation]    Kerangka awal - lengkapi kartu di builder.
# kartu: buka-halaman
    # draf: {"base":"","path":"","browser":""}
# kartu: cek-hasil
    # draf: {"nilai_a":"","nilai_b":""}
# kartu: cek-database
    # draf: {"db_rel":"","tabel":"","kolom":"","kunci":""}
# kartu: cek-hasil
    # draf: {"nilai_a":"","nilai_b":""}
