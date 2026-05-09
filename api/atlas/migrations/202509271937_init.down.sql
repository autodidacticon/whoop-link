-- Rollback: 202509271937_init.sql
-- Drops all tables in reverse dependency order.

DROP TABLE IF EXISTS pledge_evaluations CASCADE;
DROP TABLE IF EXISTS pledges CASCADE;
DROP TABLE IF EXISTS evaluation_presets CASCADE;
DROP TABLE IF EXISTS users CASCADE;
