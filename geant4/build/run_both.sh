#!/bin/bash

echo ">>> Running magnetic OFF (m=0)"
./prebioticCosmic -e 2000 -n 100 -t 6 -b run_simulation.mac -m 0

echo ">>> Done. Now running magnetic ON (m=1)"
./prebioticCosmic -e 2000 -n 100 -t 6 -b run_simulation.mac -m 1

echo ">>> Both runs completed!"
