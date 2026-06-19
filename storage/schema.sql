-- Taiwan Tech Job Market Intelligence – PostgreSQL Schema

CREATE TABLE IF NOT EXISTS jobs (
    id              SERIAL PRIMARY KEY,
    job_id          VARCHAR(32)   UNIQUE NOT NULL,
    title           TEXT          NOT NULL,
    search_keyword  TEXT,
    company_name    TEXT,
    company_id      VARCHAR(32),
    industry        TEXT,
    company_size    TEXT,
    salary_desc     TEXT,
    salary_low      INTEGER,
    salary_high     INTEGER,
    salary_avg      INTEGER,
    experience      TEXT,
    education       TEXT,
    job_type        TEXT,
    job_url         TEXT,
    appear_date     DATE,
    scraped_date    DATE          NOT NULL DEFAULT CURRENT_DATE,
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

-- Skills are stored in a separate normalised table (many-to-one)
CREATE TABLE IF NOT EXISTS job_skills (
    id      SERIAL PRIMARY KEY,
    job_id  VARCHAR(32) NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    skill   TEXT        NOT NULL,
    UNIQUE (job_id, skill)
);

-- Materialised snapshot for fast dashboard queries
CREATE TABLE IF NOT EXISTS daily_skill_counts (
    snapshot_date   DATE    NOT NULL,
    skill           TEXT    NOT NULL,
    job_count       INTEGER NOT NULL,
    PRIMARY KEY (snapshot_date, skill)
);

CREATE TABLE IF NOT EXISTS daily_salary_stats (
    snapshot_date   DATE    NOT NULL,
    role_category   TEXT    NOT NULL,   -- derived from title
    p25_salary      INTEGER,
    median_salary   INTEGER,
    p75_salary      INTEGER,
    sample_count    INTEGER,
    PRIMARY KEY (snapshot_date, role_category)
);

-- Index for common query patterns
CREATE INDEX IF NOT EXISTS idx_jobs_appear_date     ON jobs (appear_date);
CREATE INDEX IF NOT EXISTS idx_jobs_industry        ON jobs (industry);
CREATE INDEX IF NOT EXISTS idx_jobs_company_name    ON jobs (company_name);
CREATE INDEX IF NOT EXISTS idx_jobs_salary_avg      ON jobs (salary_avg);
CREATE INDEX IF NOT EXISTS idx_job_skills_skill     ON job_skills (skill);
