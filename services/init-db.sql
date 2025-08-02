-- Create databases for each service if they don't exist
CREATE DATABASE IF NOT EXISTS payment_gateway;

-- Connect to the main database
\c payment_gateway;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create schemas for each service
CREATE SCHEMA IF NOT EXISTS users;
CREATE SCHEMA IF NOT EXISTS payments;
CREATE SCHEMA IF NOT EXISTS transactions;
CREATE SCHEMA IF NOT EXISTS notifications;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS exchange_rates;
CREATE SCHEMA IF NOT EXISTS admin;

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA users TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA payments TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA transactions TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA notifications TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA audit TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA exchange_rates TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA admin TO postgres;