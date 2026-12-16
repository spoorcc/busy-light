# Build this site

You need Python 3.12 or later. Work in a virtual environment.

1. Install the documentation tools:

   ```sh
   pip install --require-hashes -r scripts/requirements-docs.txt
   ```

2. Build and test the site:

   ```sh
   scripts/build_site.sh
   ```

3. Open `build/site/index.html` in a browser.

A warning stops the build. The component tables are generated at each build, so do not edit them.
To change the text about a part, edit `docs/site/circuits/blocks.py`.
The build fails if a part of the netlist has no text.
