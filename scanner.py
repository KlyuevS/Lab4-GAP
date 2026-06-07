import json
import os
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg


RESULT_DIR = Path(os.getenv("RESULT_DIR", "results"))
DB_DSN = os.getenv("DB_DSN", "postgresql://lab4:lab4@localhost:5432/lab4")
CDXGEN_CMD = os.getenv("CDXGEN_CMD", "cdxgen")
OSV_SCANNER_CMD = os.getenv("OSV_SCANNER_CMD", "osv-scanner")


def read_os_release():
    result = {}
    for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        result[key] = value.strip('"')
    return result


def asset_uid():
    if os.getenv("ASSET_UID"):
        return os.getenv("ASSET_UID")
    for path in ["/etc/machine-id", "/var/lib/dbus/machine-id"]:
        file_path = Path(path)
        if file_path.exists():
            value = file_path.read_text(encoding="utf-8").strip()
            if value:
                return value
    return socket.gethostname()


def run(command):
    print("+", " ".join(command), flush=True)
    subprocess.run(command, check=True)


def capture(command):
    print("+", " ".join(command), flush=True)
    result = subprocess.run(command, check=True, text=True, capture_output=True)
    return result.stdout


def run_cdxgen(output_file):
    run([CDXGEN_CMD, "-t", "os", "-o", str(output_file), "--spec-version", "1.5"])


def run_osv_scanner(sbom_file, output_file):
    print("+", OSV_SCANNER_CMD, "--sbom", str(sbom_file), "--format", "json", flush=True)
    result = subprocess.run(
        [OSV_SCANNER_CMD, "--sbom", str(sbom_file), "--format", "json"],
        text=True,
        capture_output=True,
    )
    output_file.write_text(result.stdout, encoding="utf-8")
    if result.returncode not in (0, 1):
        print(result.stderr, file=sys.stderr)
        raise subprocess.CalledProcessError(result.returncode, result.args)


def component_purl(component):
    purl = component.get("purl", "")
    if purl:
        return purl
    name = component.get("name", "")
    version = component.get("version", "")
    return f"pkg:generic/{name}@{version}"


def component_ecosystem(component):
    purl = component_purl(component)
    if purl.startswith("pkg:deb/"):
        return "deb"
    if purl.startswith("pkg:npm/"):
        return "npm"
    return component.get("type", "unknown")


def sbom_packages(sbom):
    result = []
    for component in sbom.get("components", []):
        name = component.get("name", "")
        version = component.get("version", "")
        if not name or not version:
            continue
        result.append({
            "name": name,
            "version": version,
            "ecosystem": component_ecosystem(component),
            "purl": component_purl(component),
        })
    return result


def upsert_asset(cur, os_info):
    arch = capture(["dpkg", "--print-architecture"]).strip()
    cur.execute(
        """
        INSERT INTO assets (
            asset_uid, hostname, os_name, os_version, os_id, os_version_id, os_arch, os_description, updated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, now())
        ON CONFLICT (asset_uid) DO UPDATE SET
            hostname = EXCLUDED.hostname,
            os_name = EXCLUDED.os_name,
            os_version = EXCLUDED.os_version,
            os_id = EXCLUDED.os_id,
            os_version_id = EXCLUDED.os_version_id,
            os_arch = EXCLUDED.os_arch,
            os_description = EXCLUDED.os_description,
            updated_at = now()
        RETURNING id
        """,
        (
            asset_uid(),
            socket.gethostname(),
            os_info.get("NAME", ""),
            os_info.get("VERSION", ""),
            os_info.get("ID", ""),
            os_info.get("VERSION_ID", ""),
            arch,
            os_info.get("PRETTY_NAME") or (os_info.get("NAME", "") + " " + os_info.get("VERSION", "")),
        ),
    )
    return cur.fetchone()[0]


def insert_scan(cur, asset_id, scan_type, packages_count=0, vulnerabilities_count=0):
    cur.execute(
        """
        INSERT INTO scan_runs (asset_id, scan_type, collected_at, packages_count, vulnerabilities_count)
        VALUES (%s, %s, now(), %s, %s)
        RETURNING id
        """,
        (asset_id, scan_type, packages_count, vulnerabilities_count),
    )
    return cur.fetchone()[0]


def upsert_package(cur, package):
    cur.execute(
        """
        INSERT INTO packages (name, version, ecosystem, purl)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (purl) DO UPDATE SET
            name = EXCLUDED.name,
            version = EXCLUDED.version,
            ecosystem = EXCLUDED.ecosystem
        RETURNING id
        """,
        (package["name"], package["version"], package["ecosystem"], package["purl"]),
    )
    return cur.fetchone()[0]


def insert_cdxgen_result(cur, asset_id, packages):
    scan_id = insert_scan(cur, asset_id, "cdxgen", len(packages), 0)
    for package in packages:
        package_id = upsert_package(cur, package)
        cur.execute(
            "INSERT INTO scan_packages (scan_id, package_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (scan_id, package_id),
        )
    return scan_id


def severity_from_score(score):
    try:
        score = float(score)
    except (TypeError, ValueError):
        return "UNKNOWN"
    if score >= 9:
        return "CRITICAL"
    if score >= 7:
        return "HIGH"
    if score >= 4:
        return "MEDIUM"
    if score > 0:
        return "LOW"
    return "UNKNOWN"


def vulnerability_severity(vulnerability):
    for key in ["database_specific", "ecosystem_specific"]:
        value = vulnerability.get(key, {}).get("severity")
        if value:
            return str(value).upper()
    for item in vulnerability.get("severity", []):
        score = item.get("score", "")
        if score and score.replace(".", "", 1).isdigit():
            return severity_from_score(score)
    return "UNKNOWN"


def vulnerability_url(vulnerability):
    for item in vulnerability.get("references", []):
        url = item.get("url", "")
        if url:
            return url
    return ""


def osv_packages(osv_result):
    for result in osv_result.get("results", []):
        for package in result.get("packages", []):
            package_info = package.get("package", {})
            found_package = {
                "name": package_info.get("name", ""),
                "version": package_info.get("version", ""),
                "ecosystem": package_info.get("ecosystem", "").lower() or "unknown",
                "purl": package_info.get("purl", ""),
            }
            for vulnerability in package.get("vulnerabilities", []):
                yield found_package, vulnerability


def upsert_vulnerability(cur, vulnerability):
    vuln_id = vulnerability.get("id", "")
    cur.execute(
        """
        INSERT INTO vulnerabilities (vulnerability_id, summary, details, severity, source_url)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (vulnerability_id) DO UPDATE SET
            summary = EXCLUDED.summary,
            details = EXCLUDED.details,
            severity = EXCLUDED.severity,
            source_url = EXCLUDED.source_url
        RETURNING id
        """,
        (
            vuln_id,
            vulnerability.get("summary", ""),
            vulnerability.get("details", ""),
            vulnerability_severity(vulnerability),
            vulnerability_url(vulnerability),
        ),
    )
    return cur.fetchone()[0]


def insert_osv_result(cur, asset_id, osv_result):
    items = list(osv_packages(osv_result))
    scan_id = insert_scan(cur, asset_id, "osv", 0, len(items))
    for package, vulnerability in items:
        if not package["purl"]:
            package["purl"] = f"pkg:generic/{package['name']}@{package['version']}"
        package_id = upsert_package(cur, package)
        vulnerability_id = upsert_vulnerability(cur, vulnerability)
        cur.execute(
            """
            INSERT INTO package_vulnerabilities (scan_id, package_id, vulnerability_id, found_at)
            VALUES (%s, %s, %s, now())
            ON CONFLICT DO NOTHING
            """,
            (scan_id, package_id, vulnerability_id),
        )
    return scan_id, len(items)


def main():
    RESULT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    sbom_file = RESULT_DIR / f"cdxgen_{stamp}.cdx.json"
    osv_file = RESULT_DIR / f"osv_{stamp}.json"

    run_cdxgen(sbom_file)
    run_osv_scanner(sbom_file, osv_file)

    sbom = json.loads(sbom_file.read_text(encoding="utf-8"))
    osv_result = json.loads(osv_file.read_text(encoding="utf-8"))
    packages = sbom_packages(sbom)

    with psycopg.connect(DB_DSN) as conn:
        with conn.cursor() as cur:
            asset_id = upsert_asset(cur, read_os_release())
            cdxgen_scan_id = insert_cdxgen_result(cur, asset_id, packages)
            osv_scan_id, vulnerabilities_count = insert_osv_result(cur, asset_id, osv_result)
        conn.commit()

    print(json.dumps({
        "cdxgen_scan_id": cdxgen_scan_id,
        "osv_scan_id": osv_scan_id,
        "packages_count": len(packages),
        "vulnerabilities_count": vulnerabilities_count,
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        print(f"command failed: {error}", file=sys.stderr)
        raise
