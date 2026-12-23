#!/bin/bash
# Usage: rename_spi2.sh PROJECT_DIR  - renames nets SPI1_SCK/MOSI/MISO to SPI2_*. Close KiCad first: it rewrites .kicad_pro.
set -e; cd "$1"; N=EEG_Kicad_Project
if ls -a | grep -q '\.lck$'; then echo "KiCad has this project open, stopping"; exit 1; fi
sed -i -E 's/"SPI1_(SCK|MOSI|MISO)"/"SPI2_\1"/g' $N.kicad_pcb $N.kicad_sch
# stm32: labels only, the MCU symbol's own alternate pin names (SPI1_*) must stay
sed -i -E 's/^(\t\(hierarchical_label )"SPI1_(SCK|MOSI|MISO)"/\1"SPI2_\2"/' stm32.kicad_sch
sed -i 's/"pattern": "SPI1_\*"/"pattern": "SPI2_*"/' $N.kicad_pro
