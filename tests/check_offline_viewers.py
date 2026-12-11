"""Check the released HTML maps with the Windows image's real browsers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait


BROWSERS = {
    "chrome": (webdriver.Chrome, webdriver.ChromeOptions, "CHROMEWEBDRIVER", "chromedriver"),
    "edge": (webdriver.Edge, webdriver.EdgeOptions, "EDGEWEBDRIVER", "msedgedriver"),
    "firefox": (webdriver.Firefox, webdriver.FirefoxOptions, "GECKOWEBDRIVER", "geckodriver"),
}
DATASETS = {
    "caudate": {"fdr": (31, 80), "context": (78, 200)},
    "reheat": {"context": (96, 201)},
}


def open_browser(name):
    driver, option_type, variable, executable = BROWSERS[name]
    options = option_type()
    options.add_argument("-headless" if name == "firefox" else "--headless=new")
    driver_dir = os.environ.get(variable)
    if driver_dir:
        service_type = {
            "chrome": webdriver.ChromeService,
            "edge": webdriver.EdgeService,
            "firefox": webdriver.FirefoxService,
        }[name]
        suffix = ".exe" if os.name == "nt" else ""
        return driver(options=options, service=service_type(str(Path(driver_dir) / (executable + suffix))))
    return driver(options=options)


def css(driver, selector):
    return driver.find_element(By.CSS_SELECTOR, selector)


def verify_view(driver, view, counts, query, image):
    wait = WebDriverWait(driver, 25)
    css(driver, f"#view-{view}").click()
    wait.until(ec.frame_to_be_available_and_switch_to_it((By.ID, "map-frame")))
    pathways, links = counts
    wait.until(lambda d: d.execute_script("""
        const network = document.querySelector('#network');
        return network?.getBBox().width > 0 &&
            network.querySelectorAll('.node-marker').length === arguments[0] &&
            network.querySelectorAll('.edge').length === arguments[1];
    """, pathways, links))

    # Invoke the viewer's controls in its srcdoc iframe. Chromium WebDriver
    # rejects send_keys inside this file:// iframe even when the input renders.
    driver.execute_script("""
        document.getElementById('search').value = arguments[0];
        document.getElementById('find').click();
    """, query)
    wait.until(lambda d: d.execute_script("""
        return document.querySelector('#network.has-selection .label-group[aria-pressed="true"]') &&
            document.querySelector('#details table tbody tr');
    """))
    driver.execute_script("document.getElementById('network').scrollIntoView({block: 'start'})")
    if not driver.save_screenshot(str(image)):
        raise RuntimeError(f"Could not save {image}")
    driver.execute_script("document.getElementById('reset').click()")
    wait.until(lambda d: d.execute_script("""
        return !document.getElementById("network").classList.contains("has-selection") &&
            document.getElementById("search").value === "";
    """), "Reset did not restore the overview")
    driver.switch_to.default_content()
    return {"view": view, "pathways": pathways, "links": links, "pathway_focus_and_reset": "pass"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("browser", choices=BROWSERS)
    parser.add_argument("docs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("release_revision")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    results = {"release_revision": args.release_revision, "system": platform.platform(),
               "architecture": platform.machine(), "cases": []}
    with open_browser(args.browser) as driver, tempfile.TemporaryDirectory(prefix="Offline maps ") as tmp:
        driver.set_page_load_timeout(30)
        driver.set_window_size(1440, 1000)
        results.update(browser=driver.capabilities["browserName"],
                       version=driver.capabilities["browserVersion"])
        try:
            for dataset, views in DATASETS.items():
                source = args.docs / dataset
                file = Path(tmp) / f"{dataset}.html"
                shutil.copyfile(source / "index.html", file)
                manifest = json.loads((source / "provenance.json").read_text(encoding="utf-8"))
                digest = hashlib.sha256(file.read_bytes()).hexdigest()
                if digest != manifest["outputs"]["index.html"]:
                    raise RuntimeError(f"Unexpected HTML digest for {dataset}")
                driver.get(file.as_uri())
                query = ("Reactome: Base Excision Repair" if dataset == "caudate"
                         else "GO BP: Interleukin 1 mediated signaling pathway")
                for view, counts in views.items():
                    result = verify_view(driver, view, counts, query,
                                         args.output / f"{dataset}-{view}-focus.png")
                    results["cases"].append({"dataset": dataset, "html_sha256": digest, **result})
        except Exception:
            driver.save_screenshot(str(args.output / "failure.png"))
            raise
        finally:
            report = json.dumps(results, indent=2) + "\n"
            (args.output / "results.json").write_text(report, encoding="utf-8")
            print(report)


if __name__ == "__main__":
    main()
