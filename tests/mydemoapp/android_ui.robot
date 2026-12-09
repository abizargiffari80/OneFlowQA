# =====================================================================
# OneFlow QA — Tahap 0
# UI-only Sauce Labs My Demo App Android 2.3.0 via AppiumLibrary 3.2.1
# + Appium Server 3 (driver uiautomator2) di emulator OneFlow_API_34.
#
# Alur: katalog (login opsional) -> detail produk -> Add To Cart
#       -> keranjang -> checkout -> form pengiriman -> Place Order -> selesai.
#
# Jalankan (emulator + appium server harus hidup, ANDROID_HOME ter-set):
#   robot --outputdir results/mydemoapp tests/mydemoapp
# =====================================================================

*** Settings ***
Library           AppiumLibrary
Library           OperatingSystem
Library           Collections
Variables         ${CURDIR}${/}..${/}..${/}env${/}loader.py    mydemoapp    staging
Suite Teardown    Close Application
Test Tags         mydemoapp    android    ui

*** Keywords ***
Sel
    [Documentation]    Ubah resource-id pendek dari config menjadi id lengkap.
    [Arguments]    ${short_id}
    ${full}=    Set Variable    id=${MYDEMOAPP_PACKAGE}:id/${short_id}
    RETURN    ${full}

Buka Aplikasi Demo
    ${root}=    Evaluate    __import__('pathlib').Path(r'${CURDIR}').resolve().parents[1]
    ${apk}=    Join Path    ${root}    ${MYDEMOAPP_APK_REL}
    Open Application    ${MYDEMOAPP_APPIUM_SERVER}
    ...    platformName=${MYDEMOAPP_PLATFORM}
    ...    automationName=${MYDEMOAPP_AUTOMATION}
    ...    deviceName=${MYDEMOAPP_AVD}
    ...    app=${apk}
    ...    appWaitActivity=*
    ...    autoGrantPermissions=true
    ...    newCommandTimeout=300
    Set Appium Timeout    ${MYDEMOAPP_TIMEOUT}

Login Dengan Akun Demo Publik
    [Documentation]    Login lewat side menu -> Log In -> shortcut akun demo -> Login.
    ${sel_catalog}=    Sel    ${MYDEMOAPP_SEL_CATALOG_TITLE}
    ${sudah_catalog}=    Run Keyword And Return Status    Wait Until Page Contains Element    ${sel_catalog}    5s
    IF    not ${sudah_catalog}
        ${sel_title}=    Sel    ${MYDEMOAPP_SEL_LOGIN_TITLE}
        Wait Until Page Contains Element    ${sel_title}    20s
        ${sel_shortcut}=    Sel    ${MYDEMOAPP_SEL_USERNAME_SHORTCUT}
        ${sel_login}=    Sel    ${MYDEMOAPP_SEL_LOGIN_BUTTON}
        Click Element    ${sel_shortcut}
        Click Element    ${sel_login}
    ELSE
        # Buka side menu lalu pilih "Log In".
        ${sel_menu}=    Sel    ${MYDEMOAPP_SEL_MENU}
        Click Element    ${sel_menu}
        ${sel_item_login}=    Set Variable
        ...    xpath=//*[@resource-id='${MYDEMOAPP_PACKAGE}:id/itemTV' and @text='${MYDEMOAPP_SEL_MENU_LOGIN_TEXT}']
        Wait Until Page Contains Element    ${sel_item_login}    15s
        Click Element    ${sel_item_login}
        ${sel_title}=    Sel    ${MYDEMOAPP_SEL_LOGIN_TITLE}
        Wait Until Page Contains Element    ${sel_title}    20s
        ${sel_shortcut}=    Sel    ${MYDEMOAPP_SEL_USERNAME_SHORTCUT}
        ${sel_login}=    Sel    ${MYDEMOAPP_SEL_LOGIN_BUTTON}
        Click Element    ${sel_shortcut}
        Click Element    ${sel_login}
    END
    Wait Until Page Contains Element    ${sel_catalog}    30s

Buka Produk Pertama
    ${xpath_item}=    Set Variable    xpath=(//*[@resource-id='${MYDEMOAPP_PACKAGE}:id/productIV'])[1]
    Wait Until Page Contains Element    ${xpath_item}    20s
    Click Element    ${xpath_item}

Tambahkan Ke Keranjang Dari Detail
    # Warna default sudah terpilih (indikator aroundIV tampil); langsung Add To Cart.
    ${sel_add}=    Sel    ${MYDEMOAPP_SEL_ADD_TO_CART}
    Wait Until Page Contains Element    ${sel_add}    10s
    Click Element    ${sel_add}

Buka Keranjang
    ${sel_cart}=    Sel    ${MYDEMOAPP_SEL_CART_MENU}
    Wait Until Page Contains Element    ${sel_cart}    10s
    Click Element    ${sel_cart}

Gulir Ke Bawah Sampai Elemen Terlihat
    [Arguments]    ${selector}    ${maks}=6
    FOR    ${i}    IN RANGE    ${maks}
        ${ada}=    Run Keyword And Return Status    Element Should Be Visible    ${selector}
        IF    ${ada}    BREAK
        Swipe By Percent    50    70    50    25    600
    END
    Wait Until Page Contains Element    ${selector}    10s

*** Test Cases ***
01 Buka Aplikasi, Login, Dan Lihat Katalog
    Buka Aplikasi Demo
    Login Dengan Akun Demo Publik

02 Tambah Produk Ke Keranjang Dari Detail
    Buka Produk Pertama
    Tambahkan Ke Keranjang Dari Detail
    # Badge jumlah item di header: minimal 1 (toleran sisa state run sebelumnya).
    ${sel_count}=    Sel    ${MYDEMOAPP_SEL_CART_COUNT}
    Wait Until Page Contains Element    ${sel_count}    10s
    ${count}=    Get Text    ${sel_count}
    ${count_int}=    Evaluate    int('${count}')
    Should Be True    ${count_int} >= 1

03 Keranjang Dan Isi Form Checkout
    Buka Keranjang
    ${sel_checkout}=    Sel    ${MYDEMOAPP_SEL_CHECKOUT_BUTTON}
    Wait Until Page Contains Element    ${sel_checkout}    20s
    Click Element    ${sel_checkout}
    # Form pengiriman (7 kolom dari config; alamat demo).
    ${fields}=    Create Dictionary
    ...    ${MYDEMOAPP_SEL_FULLNAME}    OneFlow QA
    ...    ${MYDEMOAPP_SEL_ADDRESS1}    Jalan OneFlow 1
    ...    ${MYDEMOAPP_SEL_ADDRESS2}    Lantai 2
    ...    ${MYDEMOAPP_SEL_CITY}    Jakarta
    ...    ${MYDEMOAPP_SEL_STATE}    DKI Jakarta
    ...    ${MYDEMOAPP_SEL_ZIP}    10110
    ...    ${MYDEMOAPP_SEL_COUNTRY}    Indonesia
    FOR    ${short_id}    IN    @{fields.keys()}
        ${sel}=    Sel    ${short_id}
        Wait Until Page Contains Element    ${sel}    20s
        Clear Text    ${sel}
        Input Text    ${sel}    ${fields}[${short_id}]
    END
    ${sel_payment}=    Sel    ${MYDEMOAPP_SEL_TO_PAYMENT}
    Gulir Ke Bawah Sampai Elemen Terlihat    ${sel_payment}
    Click Element    ${sel_payment}

04 Isi Kartu, Review, Place Order, Verifikasi Selesai
    # Layar pembayaran: 4 kolom kartu (nilai demo publik milik app).
    ${sel_card}=    Sel    ${MYDEMOAPP_SEL_CARD_NAME}
    Wait Until Page Contains Element    ${sel_card}    30s
    ${cards}=    Create Dictionary
    ...    ${MYDEMOAPP_SEL_CARD_NAME}    OneFlow QA
    ...    ${MYDEMOAPP_SEL_CARD_NUMBER}    3258 1256 7568 7891
    ...    ${MYDEMOAPP_SEL_CARD_EXPIRY}    12/30
    ...    ${MYDEMOAPP_SEL_CARD_CVV}    123
    FOR    ${short_id}    IN    @{cards.keys()}
        ${sel}=    Sel    ${short_id}
        Clear Text    ${sel}
        Input Text    ${sel}    ${cards}[${short_id}]
    END
    ${sel_review}=    Sel    ${MYDEMOAPP_SEL_REVIEW_ORDER}
    Gulir Ke Bawah Sampai Elemen Terlihat    ${sel_review}
    Click Element    ${sel_review}
    # Layar review: tombol Place Order (id sama: paymentBtn).
    ${sel_place}=    Sel    ${MYDEMOAPP_SEL_PLACE_ORDER}
    Gulir Ke Bawah Sampai Elemen Terlihat    ${sel_place}
    Click Element    ${sel_place}
    ${sel_complete}=    Sel    ${MYDEMOAPP_SEL_COMPLETE_TITLE}
    ${sel_thanks}=    Sel    ${MYDEMOAPP_SEL_THANK_YOU}
    ${complete_ada}=    Run Keyword And Return Status    Wait Until Page Contains Element    ${sel_complete}    25s
    IF    not ${complete_ada}
        Capture Page Screenshot    mydemoapp-placeorder-state.png
        Log Source
    END
    Should Be True    ${complete_ada}
    Wait Until Page Contains Element    ${sel_thanks}    10s
    ${judul}=    Get Text    ${sel_complete}
    Should Contain    ${judul}    Checkout Complete
    Capture Page Screenshot    mydemoapp-checkout-complete.png
