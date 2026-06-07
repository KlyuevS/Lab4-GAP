CREATE TABLE IF NOT EXISTS assets (
    id BIGSERIAL PRIMARY KEY,
    asset_uid TEXT NOT NULL UNIQUE,
    hostname TEXT NOT NULL,
    os_name TEXT NOT NULL,
    os_version TEXT NOT NULL,
    os_id TEXT NOT NULL,
    os_version_id TEXT NOT NULL,
    os_arch TEXT NOT NULL,
    os_description TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scan_runs (
    id BIGSERIAL PRIMARY KEY,
    asset_id BIGINT NOT NULL REFERENCES assets(id),
    scan_type TEXT NOT NULL CHECK (scan_type IN ('cdxgen', 'osv')),
    collected_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    packages_count INTEGER NOT NULL DEFAULT 0,
    vulnerabilities_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS packages (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    ecosystem TEXT NOT NULL,
    purl TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS scan_packages (
    scan_id BIGINT NOT NULL REFERENCES scan_runs(id) ON DELETE CASCADE,
    package_id BIGINT NOT NULL REFERENCES packages(id),
    PRIMARY KEY (scan_id, package_id)
);

CREATE TABLE IF NOT EXISTS vulnerabilities (
    id BIGSERIAL PRIMARY KEY,
    vulnerability_id TEXT NOT NULL UNIQUE,
    summary TEXT NOT NULL DEFAULT '',
    details TEXT NOT NULL DEFAULT '',
    severity TEXT NOT NULL DEFAULT 'UNKNOWN',
    source_url TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS package_vulnerabilities (
    scan_id BIGINT NOT NULL REFERENCES scan_runs(id) ON DELETE CASCADE,
    package_id BIGINT NOT NULL REFERENCES packages(id),
    vulnerability_id BIGINT NOT NULL REFERENCES vulnerabilities(id),
    found_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (scan_id, package_id, vulnerability_id)
);

CREATE INDEX IF NOT EXISTS scan_runs_asset_type_time_idx
    ON scan_runs (asset_id, scan_type, collected_at DESC);

CREATE INDEX IF NOT EXISTS package_vulnerabilities_found_at_idx
    ON package_vulnerabilities (found_at DESC);

CREATE OR REPLACE VIEW latest_os_info AS
SELECT DISTINCT ON (a.id)
    a.asset_uid,
    a.hostname,
    a.os_name,
    a.os_version,
    a.os_id,
    a.os_version_id,
    a.os_arch,
    a.os_description,
    r.collected_at,
    r.packages_count
FROM assets a
JOIN scan_runs r ON r.asset_id = a.id AND r.scan_type = 'cdxgen'
ORDER BY a.id, r.collected_at DESC;

CREATE OR REPLACE VIEW current_package_count AS
SELECT
    a.asset_uid,
    a.hostname,
    r.collected_at,
    r.packages_count
FROM assets a
JOIN LATERAL (
    SELECT *
    FROM scan_runs
    WHERE asset_id = a.id AND scan_type = 'cdxgen'
    ORDER BY collected_at DESC
    LIMIT 1
) r ON true;

CREATE OR REPLACE VIEW current_vulnerabilities AS
SELECT
    a.asset_uid,
    a.hostname,
    p.name AS package_name,
    p.version AS package_version,
    p.ecosystem,
    p.purl,
    v.vulnerability_id,
    v.summary,
    v.severity,
    pv.found_at
FROM assets a
JOIN LATERAL (
    SELECT *
    FROM scan_runs
    WHERE asset_id = a.id AND scan_type = 'osv'
    ORDER BY collected_at DESC
    LIMIT 1
) r ON true
JOIN package_vulnerabilities pv ON pv.scan_id = r.id
JOIN packages p ON p.id = pv.package_id
JOIN vulnerabilities v ON v.id = pv.vulnerability_id;

CREATE OR REPLACE VIEW vulnerability_count_by_severity AS
SELECT
    severity,
    COUNT(*)::INTEGER AS vulnerabilities_count
FROM current_vulnerabilities
GROUP BY severity;

CREATE OR REPLACE VIEW scan_heartbeat AS
SELECT
    scan_type,
    EXTRACT(EPOCH FROM MAX(collected_at))::BIGINT AS last_scan_timestamp
FROM scan_runs
GROUP BY scan_type;
