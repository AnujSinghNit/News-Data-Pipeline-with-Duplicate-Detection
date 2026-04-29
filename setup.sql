-- ============================================================
--  News Pipeline Project — Database & Table Setup
--  Run this first before executing the Python scripts
-- ============================================================

-- 1. Create & select the database
CREATE DATABASE IF NOT EXISTS news_pipeline_db;
USE news_pipeline_db;

-- 2. Create the "news" table  (source / staging table)
CREATE TABLE IF NOT EXISTS news (
    newsid  INT AUTO_INCREMENT PRIMARY KEY,
    portalid VARCHAR(50)  NOT NULL,
    town     VARCHAR(100) NOT NULL,
    news     TEXT         NOT NULL,
    date     DATE         NOT NULL
);

-- 3. Create the "kf_docmnt" table  (deduplicated destination table)
CREATE TABLE IF NOT EXISTS kf_docmnt (
    kfid     INT AUTO_INCREMENT PRIMARY KEY,
    portalid VARCHAR(50)  NOT NULL,
    town     VARCHAR(100) NOT NULL,
    news     TEXT         NOT NULL,
    date     DATE         NOT NULL
);

-- 4. Insert 9 sample rows (rows 4 and 7 are intentional duplicates)
INSERT INTO news (portalid, town, news, date) VALUES
('PORTAL_01', 'Mumbai',
 'Mumbai local train services disrupted due to heavy rainfall causing major delays across all lines.',
 '2024-06-01'),
('PORTAL_02', 'Delhi',
 'Delhi government announces new electric bus fleet to reduce air pollution in the capital city.',
 '2024-06-02'),
('PORTAL_03', 'Kolkata',
 'Kolkata hosts international film festival attracting filmmakers from over 50 countries worldwide.',
 '2024-06-03'),
-- Duplicate of row 1
('PORTAL_01', 'Mumbai',
 'Mumbai local train services disrupted due to heavy rainfall causing major delays across all lines.',
 '2024-06-01'),
('PORTAL_04', 'Chennai',
 'Chennai tech park expansion creates 10000 new IT jobs boosting employment in the southern region.',
 '2024-06-04'),
('PORTAL_05', 'Pune',
 'Pune metro project phase two construction begins connecting key suburbs to the city center.',
 '2024-06-05'),
-- Duplicate of row 2
('PORTAL_02', 'Delhi',
 'Delhi government announces new electric bus fleet to reduce air pollution in the capital city.',
 '2024-06-02'),
('PORTAL_06', 'Jaipur',
 'Jaipur pink city marathon draws over 5000 runners from across India celebrating fitness and heritage.',
 '2024-06-06'),
('PORTAL_07', 'Hyderabad',
 'Hyderabad startup ecosystem secures record funding of 2 billion dollars in the first half of 2024.',
 '2024-06-07');

-- 5. Quick sanity-check
SELECT * FROM news;
