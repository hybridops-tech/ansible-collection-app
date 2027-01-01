"""Reject collection releases with GNS3 pins absent from the Ubuntu PPA."""

import gzip
from pathlib import Path
from urllib.request import urlopen

import yaml

ROOT = Path(__file__).resolve().parents[2]
PPA = "https://ppa.launchpadcontent.net/gns3/ppa/ubuntu"


def server_versions(index: str) -> set[str]:
    versions = set()
    for package in index.split("\n\n"):
        fields = dict(line.split(": ", 1) for line in package.splitlines()
                      if line.startswith(("Package: ", "Version: ")))
        if fields.get("Package") == "gns3-server" and fields.get("Version"):
            versions.add(fields["Version"])
    return versions


def main() -> None:
    defaults = ROOT / "roles/gns3_server/defaults/main.yml"
    pins = yaml.safe_load(defaults.read_text(encoding="utf-8"))["gns3_server_package_versions"]
    if not pins:
        raise SystemExit("No GNS3 server package pins are configured.")
    missing = []
    for suite, pin in pins.items():
        url = f"{PPA}/dists/{suite}/main/binary-amd64/Packages.gz"
        with urlopen(url, timeout=30) as response:
            versions = server_versions(gzip.decompress(response.read()).decode())
        if pin in versions:
            print(f"{suite}: gns3-server={pin} is available")
        else:
            available = ", ".join(sorted(versions)) or "none"
            missing.append(f"{suite}: gns3-server={pin} is unavailable (available: {available})")
    if missing:
        raise SystemExit("\n".join(missing))


if __name__ == "__main__":
    main()
