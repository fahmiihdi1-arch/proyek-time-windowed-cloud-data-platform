-- 1. Clean Fact Table
CREATE TABLE IF NOT EXISTS fact_earthquakes (
    event_id            TEXT PRIMARY KEY,
    event_time_utc      TIMESTAMPTZ NOT NULL,
    magnitude           DOUBLE PRECISION NOT NULL,
    depth_km            DOUBLE PRECISION NOT NULL,
    latitude            DOUBLE PRECISION NOT NULL,
    longitude           DOUBLE PRECISION NOT NULL,
    place               TEXT,
    region              TEXT,
    tsunami             INTEGER DEFAULT 0,
    alert               TEXT,
    event_type          TEXT,
    significance        INTEGER,
    magnitude_category  TEXT,
    depth_category      TEXT,
    event_date_utc      DATE,
    event_hour_utc      INTEGER,
    day_of_week         TEXT,
    run_id              TEXT
);

-- 2. Summary Table: Berdasarkan Kategori Magnitudo
CREATE TABLE IF NOT EXISTS summary_by_magnitude (
    magnitude_category  TEXT PRIMARY KEY,
    event_count         INTEGER,
    avg_magnitude       DOUBLE PRECISION,
    avg_depth_km        DOUBLE PRECISION,
    tsunami_count       INTEGER
);

-- 3. Summary Table: Berdasarkan Kategori Kedalaman
CREATE TABLE IF NOT EXISTS summary_by_depth (
    depth_category      TEXT PRIMARY KEY,
    event_count         INTEGER,
    avg_magnitude       DOUBLE PRECISION,
    avg_depth_km        DOUBLE PRECISION,
    tsunami_count       INTEGER
);

-- 4. Summary Table: Tren Harian & Per Jam UTC
CREATE TABLE IF NOT EXISTS summary_daily_hourly_utc (
    event_date_utc      DATE,
    event_hour_utc      INTEGER,
    event_count         INTEGER,
    avg_magnitude       DOUBLE PRECISION,
    PRIMARY KEY (event_date_utc, event_hour_utc)
);

-- 5. Summary Table: Berdasarkan Negara / Wilayah
CREATE TABLE IF NOT EXISTS summary_by_region (
    region              TEXT PRIMARY KEY,
    event_count         INTEGER,
    avg_magnitude       DOUBLE PRECISION,
    max_magnitude       DOUBLE PRECISION,
    tsunami_count       INTEGER
);

-- 6. Audit Log Table
CREATE TABLE IF NOT EXISTS pipeline_run_audit (
    run_id                  TEXT PRIMARY KEY,
    window_start_utc        TIMESTAMPTZ,
    window_end_utc          TIMESTAMPTZ,
    raw_count               INTEGER,
    clean_count             INTEGER,
    rejected_count          INTEGER,
    execution_duration_sec  DOUBLE PRECISION,
    status                  TEXT,
    created_at              TIMESTAMPTZ DEFAULT NOW()
);
