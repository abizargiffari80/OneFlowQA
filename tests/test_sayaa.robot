*** Settings ***
Documentation    Dibuat dengan OneFlow Studio.
Resource    kartu.resource
Library    ../resources/SecretStore.py
Library    ../resources/api_client.py
Variables     env/loader.py    examples    staging
Library       resources/SecretStore.py
Resource      resources/kartu.resource

*** Test Cases ***
Test Baru
    [Documentation]    Kerangka awal - lengkapi kartu di builder.
# kartu: login-api
    # draf: {"url":"","endpoint":"","email":"","password_env":""}
# kartu: api-request
    # draf: {"cfg":"{\"method\":\"GET\",\"url\":\"\",\"path\":\"\",\"timeout\":\"10s\",\"params\":[{\"k\":\"\",\"v\":\"\"},{\"k\":\"\",\"v\":\"\"},{\"k\":\"\",\"v\":\"\"}],\"headers\":[{\"k\":\"\",\"v\":\"\"},{\"k\":\"\",\"v\":\"@cfg:alamat_server\"},{\"k\":\"\",\"v\":\"@cfg:alamat_web\"}],\"auth\":{\"type\":\"none\"},\"body\":{\"type\":\"none\",\"text\":\"\"},\"extract\":[],\"assert\":{}}"}
