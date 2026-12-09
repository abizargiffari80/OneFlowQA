# Inisialisasi project examples - redaksi otomatis: library SecretStore
# membawa listener redaksi, dimuat di sini agar semua suite di bawah folder
# ini (termasuk yang tidak mengimpor SecretStore) tetap terlindungi.
# (RF 7.5 tidak mendukung robot.toml dan 'Import Listener' bukan keyword BuiltIn.)
*** Settings ***
Suite Setup    Import Library    ${CURDIR}${/}..${/}..${/}resources${/}SecretStore.py
