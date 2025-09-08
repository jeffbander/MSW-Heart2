-- MSW CVI PTO Tracker Database Schema
-- PostgreSQL (Neon) Database Schema for Node.js Migration

-- Drop existing tables if they exist (for clean migration)
DROP TABLE IF EXISTS pto_requests CASCADE;
DROP TABLE IF EXISTS team_members CASCADE;
DROP TABLE IF EXISTS managers CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- Create Users table (base table for inheritance)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    pto_balance_hours DECIMAL(5,2) DEFAULT 60.0,
    pto_refresh_date DATE DEFAULT '2025-01-01',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Team Members table
CREATE TABLE team_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    team VARCHAR(20) NOT NULL CHECK (team IN ('admin', 'clinical')),
    position VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Managers table
CREATE TABLE managers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(30) NOT NULL CHECK (role IN ('admin', 'clinical', 'superadmin', 'moa_supervisor', 'echo_supervisor')),
    password_hash VARCHAR(256) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create PTO Requests table
CREATE TABLE pto_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    member_id UUID NOT NULL REFERENCES team_members(id) ON DELETE CASCADE,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    pto_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'approved', 'completed', 'denied')),
    manager_team VARCHAR(20) NOT NULL,
    denial_reason TEXT,
    
    -- Partial day support
    is_partial_day BOOLEAN DEFAULT FALSE,
    start_time TIME,
    end_time TIME,
    reason TEXT,
    
    -- Workflow tracking
    timekeeping_complete VARCHAR(3) DEFAULT 'No' CHECK (timekeeping_complete IN ('Yes', 'No')),
    coverage_arranged VARCHAR(3) DEFAULT 'No' CHECK (coverage_arranged IN ('Yes', 'No')),
    workflow_complete VARCHAR(3) DEFAULT 'No' CHECK (workflow_complete IN ('Yes', 'No')),
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Constraints
    CONSTRAINT check_dates CHECK (end_date >= start_date),
    CONSTRAINT check_partial_times CHECK (
        (is_partial_day = FALSE) OR 
        (is_partial_day = TRUE AND start_time IS NOT NULL AND end_time IS NOT NULL AND end_time > start_time)
    )
);

-- Create indexes for performance
CREATE INDEX idx_pto_status_team ON pto_requests(status, manager_team);
CREATE INDEX idx_pto_member_status ON pto_requests(member_id, status);
CREATE INDEX idx_pto_dates ON pto_requests(start_date, end_date);
CREATE INDEX idx_pto_created ON pto_requests(created_at DESC);
CREATE INDEX idx_user_email ON users(email);
CREATE INDEX idx_member_position ON team_members(position);
CREATE INDEX idx_member_team ON team_members(team);
CREATE INDEX idx_manager_role ON managers(role);

-- Create update trigger for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_team_members_updated_at BEFORE UPDATE ON team_members
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_managers_updated_at BEFORE UPDATE ON managers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_pto_requests_updated_at BEFORE UPDATE ON pto_requests
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create view for employee PTO summary
CREATE OR REPLACE VIEW employee_pto_summary AS
SELECT 
    u.id as user_id,
    u.name,
    u.email,
    tm.team,
    tm.position,
    u.pto_balance_hours,
    ROUND(u.pto_balance_hours / 7.5, 1) as pto_balance_days,
    u.pto_refresh_date,
    COALESCE(approved.total_hours, 0) as used_hours,
    COALESCE(ROUND(approved.total_hours / 7.5, 1), 0) as used_days,
    u.pto_balance_hours - COALESCE(approved.total_hours, 0) as remaining_hours,
    ROUND((u.pto_balance_hours - COALESCE(approved.total_hours, 0)) / 7.5, 1) as remaining_days,
    COALESCE(pending.count, 0) as pending_requests
FROM users u
LEFT JOIN team_members tm ON u.id = tm.user_id
LEFT JOIN (
    SELECT 
        member_id,
        SUM(
            CASE 
                WHEN is_partial_day = true THEN 
                    EXTRACT(EPOCH FROM (end_time - start_time)) / 3600
                ELSE 
                    (DATE_PART('day', end_date - start_date) + 1) * 7.5
            END
        ) as total_hours
    FROM pto_requests
    WHERE status IN ('in_progress', 'approved', 'completed')
    GROUP BY member_id
) approved ON tm.id = approved.member_id
LEFT JOIN (
    SELECT member_id, COUNT(*) as count
    FROM pto_requests
    WHERE status = 'pending'
    GROUP BY member_id
) pending ON tm.id = pending.member_id;

-- Create view for dashboard statistics
CREATE OR REPLACE VIEW dashboard_stats AS
SELECT 
    manager_team,
    status,
    COUNT(*) as request_count,
    DATE(created_at) as date
FROM pto_requests
GROUP BY manager_team, status, DATE(created_at);

-- Create view for calendar events
CREATE OR REPLACE VIEW calendar_events AS
SELECT 
    pr.id,
    pr.start_date,
    pr.end_date,
    pr.pto_type,
    pr.status,
    pr.is_partial_day,
    pr.start_time,
    pr.end_time,
    u.name as employee_name,
    u.email as employee_email,
    tm.position,
    tm.team
FROM pto_requests pr
JOIN team_members tm ON pr.member_id = tm.id
JOIN users u ON tm.user_id = u.id
WHERE pr.status IN ('approved', 'in_progress', 'completed');

-- Insert default managers
INSERT INTO users (id, name, email, pto_balance_hours, pto_refresh_date) VALUES
    ('11111111-1111-1111-1111-111111111111', 'Admin Manager', 'admin.manager@mswcvi.com', 60.0, '2025-01-01'),
    ('22222222-2222-2222-2222-222222222222', 'Clinical Manager', 'clinical.manager@mswcvi.com', 60.0, '2025-01-01'),
    ('33333333-3333-3333-3333-333333333333', 'Super Admin', 'superadmin@mswcvi.com', 60.0, '2025-01-01'),
    ('44444444-4444-4444-4444-444444444444', 'MOA Supervisor', 'moa.supervisor@mswcvi.com', 60.0, '2025-01-01'),
    ('55555555-5555-5555-5555-555555555555', 'Echo Supervisor', 'echo.supervisor@mswcvi.com', 60.0, '2025-01-01');

-- Password hashes are for development only (admin123, clinical123, super123, moa123, echo123)
-- In production, use proper bcrypt hashes
INSERT INTO managers (user_id, role, password_hash) VALUES
    ('11111111-1111-1111-1111-111111111111', 'admin', '$2b$10$YourHashHere'),
    ('22222222-2222-2222-2222-222222222222', 'clinical', '$2b$10$YourHashHere'),
    ('33333333-3333-3333-3333-333333333333', 'superadmin', '$2b$10$YourHashHere'),
    ('44444444-4444-4444-4444-444444444444', 'moa_supervisor', '$2b$10$YourHashHere'),
    ('55555555-5555-5555-5555-555555555555', 'echo_supervisor', '$2b$10$YourHashHere');

-- Function to calculate PTO duration in hours
CREATE OR REPLACE FUNCTION calculate_pto_hours(
    p_start_date DATE,
    p_end_date DATE,
    p_is_partial BOOLEAN,
    p_start_time TIME,
    p_end_time TIME
) RETURNS DECIMAL AS $$
BEGIN
    IF p_is_partial THEN
        RETURN EXTRACT(EPOCH FROM (p_end_time - p_start_time)) / 3600;
    ELSE
        RETURN (DATE_PART('day', p_end_date - p_start_date) + 1) * 7.5;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Function to auto-complete requests past their end date
CREATE OR REPLACE FUNCTION auto_complete_requests() RETURNS INTEGER AS $$
DECLARE
    updated_count INTEGER;
BEGIN
    UPDATE pto_requests
    SET status = 'completed'
    WHERE status = 'approved'
    AND end_date < CURRENT_DATE;
    
    GET DIAGNOSTICS updated_count = ROW_COUNT;
    RETURN updated_count;
END;
$$ LANGUAGE plpgsql;

-- Function to refresh PTO balances
CREATE OR REPLACE FUNCTION refresh_pto_balances() RETURNS INTEGER AS $$
DECLARE
    updated_count INTEGER;
BEGIN
    UPDATE users
    SET 
        pto_balance_hours = 60.0,
        pto_refresh_date = pto_refresh_date + INTERVAL '1 year'
    WHERE pto_refresh_date <= CURRENT_DATE;
    
    GET DIAGNOSTICS updated_count = ROW_COUNT;
    RETURN updated_count;
END;
$$ LANGUAGE plpgsql;