# Run the hardware checks

This guide runs the schematic and board checks on your computer, as CI does.

You need KiCad 10.0 with `kicad-cli`, and Python with the packages of `scripts/requirements-fab.txt`.

1. Go to the top folder of the repository.

2. Run the hardware script:

   ```sh
   scripts/ci_hw.sh
   ```

3. Read every line that says `NOT RUN`. Such a check did not run and did not pass.

The script writes its reports into a temporary folder. Set `HW_CI_OUT` to choose the folder.

## Compare the netlist with the schematic

The tables of this site come from the stored netlist `hw/kicad/tests/data/board.net`.

1. Export the netlist of the stored schematic:

   ```sh
   kicad-cli sch export netlist --format kicadsexpr --output /tmp/board.net hw/kicad/board/lumnal.kicad_sch
   ```

2. Compare the two files:

   ```sh
   python3 scripts/docs_netlist_compare.py hw/kicad/tests/data/board.net /tmp/board.net
   ```

The command reports `netlist compare: no difference`.
If it reports a difference, the stored netlist or the schematic is out of date.
