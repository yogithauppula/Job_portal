-- =====================================================================
-- MySQL 8 Database Setup Script for HirePulse Job Portal
-- Run this in MySQL Workbench or MySQL Command Line Client:
--   mysql -u root -p < database_setup.sql
-- =====================================================================

-- 1. Create database with full Unicode support (utf8mb4)
CREATE DATABASE IF NOT EXISTS job_portal_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- 2. (Optional, recommended for production) Create a dedicated app user.
--    Replace 'StrongPassword123!' with your own password and update .env
-- CREATE USER IF NOT EXISTS 'jobportal_user'@'localhost' IDENTIFIED BY 'StrongPassword123!';
-- GRANT ALL PRIVILEGES ON job_portal_db.* TO 'jobportal_user'@'localhost';
-- FLUSH PRIVILEGES;

-- 3. Verify database selection
USE job_portal_db;
SELECT 'job_portal_db is ready!' AS status;
