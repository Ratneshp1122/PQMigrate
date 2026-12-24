CREATE TABLE IF NOT EXISTS evidence_job(
 id bigint generated always as identity primary key, tenant text not null,
 snapshot text not null, engine text not null, stage text not null default 'queued',
 attempts int not null default 0, lease timestamptz, ticket uuid,
 created timestamptz not null default now(), unique(tenant,snapshot,engine),
 check(stage in ('queued','running','done','dead')));
CREATE INDEX IF NOT EXISTS waiting ON evidence_job(stage,lease,id) WHERE stage IN ('queued','running');
CREATE INDEX IF NOT EXISTS history ON evidence_job(tenant,id DESC);
CREATE TABLE IF NOT EXISTS artifact(
 tenant text not null, digest text not null, data jsonb not null, primary key(tenant,digest));
CREATE TABLE IF NOT EXISTS receipt(
 job bigint primary key references evidence_job(id) ON DELETE CASCADE,
 tenant text not null, digest text not null, foreign key(tenant,digest) references artifact(tenant,digest));
CREATE TABLE IF NOT EXISTS journal(
 id bigint generated always as identity primary key, tenant text not null, job bigint not null,
 event text not null, recorded timestamptz not null default clock_timestamp());
CREATE OR REPLACE FUNCTION protect_events() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Audit entries are append-only'; END $$;
DROP TRIGGER IF EXISTS preserve_history ON journal;
CREATE TRIGGER preserve_history BEFORE UPDATE OR DELETE OR TRUNCATE ON journal
FOR EACH STATEMENT EXECUTE FUNCTION protect_events();
