-- Memory Jar Database Initialization
-- This script initializes the database with basic setup

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create schema version table for tracking migrations
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT
);

-- Initial version marker
INSERT INTO schema_version (version, description)
VALUES (0, 'Initial database setup')
ON CONFLICT (version) DO NOTHING;

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE memory_jar TO memory_jar_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO memory_jar_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO memory_jar_user;
