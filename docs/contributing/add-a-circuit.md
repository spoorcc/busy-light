# Add a circuit simulation

A circuit is a Python file that lists elements on a grid. The build writes the simulator text from it.

1. Write `docs/site/circuits/<name>.py` with a function `build(net)` that returns a `Circuit`.
2. Take each resistor value from the netlist with `part()`.
3. Name the board pin of each terminal as `REF.PIN`.
4. List each part that you leave out in `left_out`, with the reason.
5. Add the name and the frame height to `CIRCUITS` in `scripts/docs_sim.py`.
6. Include `_generated/sim-<name>.md` and `_generated/sources-<name>.md` in the explanation page.
7. Add the buttons with `control()`, the sliders with `level()` and the live values with `readout()`.
8. Write each experiment in the page as numbered steps with the expected result.
9. Add a browser test for each experiment in `docs/site/browser_tests/test_experiments.py`.
10. Build the site with `scripts/build_site.sh`.

The build fails if the drawn connections differ from the netlist. The simulation is not verification evidence:
the behaviour of each IC is a simple substitute that you write.
