# Inisialisasi root tests/ - memuat SecretStore (pembawa listener redaksi)
# untuk seluruh pohon test, termasuk suite yang tidak mengimpornya langsung.
*** Settings ***
Suite Setup    Import Library    ${CURDIR}${/}..${/}resources${/}SecretStore.py
