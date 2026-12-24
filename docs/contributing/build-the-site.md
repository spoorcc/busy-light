# Build this site

You need Python 3.12 or later, Node.js 26, git and a network connection. Work in a virtual environment.

1. Install the documentation tools:

   ```sh
   pip install --require-hashes -r scripts/requirements-docs.txt
   ```

2. Install the test browser:

   ```sh
   playwright install chromium
   ```

3. Build and test the site:

   ```sh
   scripts/build_site.sh
   ```

4. Start a local web server:

   ```sh
   python3 -m http.server --directory build/site
   ```

5. Open `http://localhost:8000` in a browser. The simulations do not run from a file.

A warning stops the build. The component tables are generated at each build, so do not edit them.
To change the text about a part, edit `docs/site/circuits/blocks.py`.
The build fails if a part of the netlist has no text.

## Update the compliance file

After a change in `docs/regulatory/`, run this command:

```sh
scripts/update_compliance.sh
```

The print file is `build/lumnal-compliance-file.pdf`. To use another Chromium, set `LUMNAL_CHROMIUM` to its program file.
The [regulatory README](../regulatory/README.md) lists what to do for each type of change.
