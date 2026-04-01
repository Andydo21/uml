# database

## Purpose
Database setup artifacts used in local/dev environments.

## Typical Contents
- init SQL
- seed SQL
- helper scripts

## Policy
- Schema evolution should primarily be tracked via Django migrations in each service.
- Keep SQL scripts idempotent when possible.
