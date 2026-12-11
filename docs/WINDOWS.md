# Build and view maps on Windows

Open a downloaded map directly in a Windows browser. Extract the ZIP first if the map is packaged in one. Open the HTML file from File Explorer, or use the browser's Open File command. Viewing an existing map requires only the HTML file and a browser.

## Build under WSL 2

The v0.4.1 builder was verified on Ubuntu x86-64 and macOS arm64. Windows users can run the Ubuntu workflow under Windows Subsystem for Linux (WSL) 2. WSL is a separate environment from the native Windows builder, which remains unsupported for this release.

1. In an administrator PowerShell window, run `wsl --install -d Ubuntu-24.04` and restart if prompted. Run `wsl -l -v` to check that the distribution uses version 2. [Microsoft installation guide](https://learn.microsoft.com/en-us/windows/wsl/install)
2. Open Ubuntu and install the build tools. Install **R 4.6.1** for Ubuntu and ensure its `Rscript` is on your Linux PATH. Check both interpreters inside Ubuntu before running the example. [R for Ubuntu](https://cran.r-project.org/bin/linux/ubuntu/)

   ```bash
   sudo apt update
   sudo apt install git curl build-essential python3.12 python3.12-venv libglpk-dev libxml2-dev gfortran
   python3.12 --version
   Rscript --version
   ```

3. From your Ubuntu home directory, check out the release and build the examples with the release dependency pins.

   ```bash
   git clone --branch v0.4.1 https://github.com/lrbarrall/interactive-gene-set-enrichment-maps.git
   cd interactive-gene-set-enrichment-maps
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install software/build_interactive_enrichment_map-0.4.1-py3-none-any.whl scipy==1.13.1
   Rscript --vanilla scripts/install_r_dependencies.R .Rlib
   bash scripts/check_examples.sh example-output .Rlib
   ```

4. Run `explorer.exe .` from the repository directory in Ubuntu. In File Explorer, copy `example-output/caudate/index.html` or `example-output/reheat/index.html` to a Windows folder and open it in the browser. Rename the files when copying both into the same folder.

Use the [map-building vignette](MAKE_YOUR_OWN_MAP.md) for your own input. The [Windows viewer workflow](https://github.com/lrbarrall/interactive-gene-set-enrichment-maps/actions/workflows/verify-windows-viewers.yml) opens the tagged v0.4.1 HTML files in headless Windows browsers and records browser versions, graph counts, and focus screenshots. The workflow tests browser viewing on Windows Server 2025. The WSL steps follow the Ubuntu procedure and have no separate WSL verification result.
