#!/bin/bash

echo ">>> Processing nofield output from geant4"
python scripts/process_geant4_output.py \
  --input geant4/build/prebioticCosmic_nofield.root \
  --output atchem2/nofield/input-photo/photolysis.config \
  --flux 1e6 \
  --plot

echo ">>> Processing withfield output from geant4"
python scripts/process_geant4_output.py \
  --input geant4/build/prebioticCosmic_field.root \
  --output atchem2/withfield/input-photo/photolysis.config \
  --flux 1e6 \
  --plot


echo ">>> Both runs completed!"
