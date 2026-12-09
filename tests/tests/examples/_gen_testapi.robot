*** Settings ***
Documentation    Dibuat dengan OneFlow Studio.
Library    ../../resources/SecretStore.py
Resource   ../../resources/kartu.resource
Library    DatabaseLibrary

*** Test Cases ***
Test Baru
    [Documentation]    Kerangka awal - lengkapi kartu di builder.

# kartu: login-api
Login Ke API    %{EXAMPLES_API_URL}    %{EXAMPLES_ENDPOINT_LOGIN}    %{EXAMPLES_DEMO_EMAIL}    %{%{EXAMPLES_DEMO_PASSWORD}}
