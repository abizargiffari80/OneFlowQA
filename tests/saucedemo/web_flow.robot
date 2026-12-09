# =====================================================================
# OneFlow QA — Tahap 0
# Web UI Sauce Demo (https://www.saucedemo.com/) — aplikasi demo publik.
# Kredensial demo publik berasal dari projects/saucedemo.yaml.
# Jalankan:
#   robot --outputdir results/saucedemo tests/saucedemo
# =====================================================================

*** Settings ***
Library           Browser
Variables         ${CURDIR}${/}..${/}..${/}env${/}loader.py    saucedemo    staging
Suite Teardown    Close Browser
Test Tags         saucedemo    web

*** Test Cases ***
Login, Tambah Ke Keranjang, Dan Checkout Sampai Selesai
    New Browser    ${SAUCEDEMO_BROWSER}    headless=True
    New Page    ${SAUCEDEMO_URL}
    Fill Text    id=user-name    ${SAUCEDEMO_USER}
    # Password demo publik; tetap diketik dengan log level NONE sebagai disiplin.
    ${level}=    Set Log Level    NONE
    Fill Text    id=password    ${SAUCEDEMO_PASSWORD}
    Set Log Level    ${level}
    Click    id=login-button
    Wait For Elements State    css=.inventory_list    visible    timeout=${SAUCEDEMO_BROWSER_TIMEOUT}
    Click    css=[data-test="add-to-cart-sauce-labs-backpack"]
    ${count}=    Get Text    css=.shopping_cart_badge
    Should Be Equal    ${count}    1
    Click    css=.shopping_cart_link
    Wait For Elements State    css=.cart_list    visible    timeout=${SAUCEDEMO_BROWSER_TIMEOUT}
    Click    css=[data-test="checkout"]
    Fill Text    css=[data-test="firstName"]    OneFlow
    Fill Text    css=[data-test="lastName"]    QA
    Fill Text    css=[data-test="postalCode"]    12345
    Click    css=[data-test="continue"]
    Click    css=[data-test="finish"]
    Wait For Elements State    css=[data-test="complete-header"]    visible    timeout=${SAUCEDEMO_BROWSER_TIMEOUT}
    ${msg}=    Get Text    css=[data-test="complete-header"]
    Should Contain    ${msg}    Thank you
    Take Screenshot    saucedemo-checkout-complete
