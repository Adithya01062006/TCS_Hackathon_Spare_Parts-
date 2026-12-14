-- ============================================================================
-- AI-Based Spare Parts Demand and Maintenance Prioritization Planner
-- Database Schema: spare_parts_ai_planner (MySQL 8.0+)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS spare_parts_ai_planner
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE spare_parts_ai_planner;

-- 1. Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL,
    email VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    role ENUM('admin', 'engineer', 'inventory_manager') NOT NULL DEFAULT 'engineer',
    department VARCHAR(100) DEFAULT 'Operations',
    phone VARCHAR(30) DEFAULT NULL,
    low_stock_alert_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    maintenance_alert_days INT NOT NULL DEFAULT 7,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_username UNIQUE (username),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_alert_days CHECK (maintenance_alert_days >= 1 AND maintenance_alert_days <= 90)
) ENGINE=InnoDB;

-- 2. Machines table
CREATE TABLE IF NOT EXISTS machines (
    id INT AUTO_INCREMENT PRIMARY KEY,
    machine_code VARCHAR(50) NOT NULL,
    name VARCHAR(120) NOT NULL,
    machine_type VARCHAR(80) NOT NULL,
    department VARCHAR(80) NOT NULL,
    location VARCHAR(120) NOT NULL,
    manufacturer VARCHAR(100) DEFAULT NULL,
    model_number VARCHAR(80) DEFAULT NULL,
    installation_date DATE DEFAULT NULL,
    operating_hours DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    rated_service_interval_hours DECIMAL(10, 2) NOT NULL DEFAULT 2000.00,
    hours_since_last_maintenance DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    last_maintenance_date DATE DEFAULT NULL,
    next_scheduled_maintenance DATE DEFAULT NULL,
    condition_status ENUM('Optimal', 'Good', 'Fair', 'Poor', 'Critical') NOT NULL DEFAULT 'Good',
    operational_status ENUM('Running', 'Idle', 'Under Maintenance', 'Down') NOT NULL DEFAULT 'Running',
    criticality_level ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL DEFAULT 'Medium',
    calculated_priority ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL DEFAULT 'Low',
    priority_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    priority_explanation TEXT DEFAULT NULL,
    is_demo_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_machines_code UNIQUE (machine_code),
    CONSTRAINT chk_machines_hours CHECK (operating_hours >= 0 AND rated_service_interval_hours > 0 AND hours_since_last_maintenance >= 0),
    CONSTRAINT chk_machines_priority_score CHECK (priority_score >= 0 AND priority_score <= 100)
) ENGINE=InnoDB;

-- 3. Spare Parts table
CREATE TABLE IF NOT EXISTS spare_parts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    part_number VARCHAR(50) NOT NULL,
    name VARCHAR(120) NOT NULL,
    category VARCHAR(80) NOT NULL,
    description TEXT DEFAULT NULL,
    unit_of_measure VARCHAR(30) NOT NULL DEFAULT 'pcs',
    current_stock INT NOT NULL DEFAULT 0,
    minimum_stock INT NOT NULL DEFAULT 10,
    reorder_point INT NOT NULL DEFAULT 15,
    maximum_stock INT NOT NULL DEFAULT 100,
    unit_cost DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    lead_time_days INT NOT NULL DEFAULT 7,
    supplier_name VARCHAR(120) DEFAULT NULL,
    supplier_contact VARCHAR(120) DEFAULT NULL,
    warehouse_location VARCHAR(80) DEFAULT NULL,
    compatible_machine_type VARCHAR(80) DEFAULT NULL,
    is_demo_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_spare_parts_number UNIQUE (part_number),
    CONSTRAINT chk_parts_stock CHECK (current_stock >= 0 AND minimum_stock >= 0 AND reorder_point >= 0 AND maximum_stock >= minimum_stock),
    CONSTRAINT chk_parts_cost CHECK (unit_cost >= 0 AND lead_time_days >= 1)
) ENGINE=InnoDB;

-- 4. Inventory Transactions table
CREATE TABLE IF NOT EXISTS inventory_transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    spare_part_id INT NOT NULL,
    machine_id INT DEFAULT NULL,
    user_id INT DEFAULT NULL,
    transaction_type ENUM('IN', 'OUT', 'ADJUSTMENT') NOT NULL,
    quantity INT NOT NULL,
    previous_stock INT NOT NULL,
    new_stock INT NOT NULL,
    reference_number VARCHAR(80) DEFAULT NULL,
    notes TEXT DEFAULT NULL,
    is_demo_data BOOLEAN NOT NULL DEFAULT FALSE,
    transaction_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inv_tx_part FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE CASCADE,
    CONSTRAINT fk_inv_tx_machine FOREIGN KEY (machine_id) REFERENCES machines(id) ON DELETE SET NULL,
    CONSTRAINT fk_inv_tx_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT chk_inv_tx_qty CHECK (quantity > 0 AND previous_stock >= 0 AND new_stock >= 0),
    INDEX idx_inv_tx_part_date (spare_part_id, transaction_date)
) ENGINE=InnoDB;

-- 5. Historical Demand table (daily/weekly aggregated consumption for ML training)
CREATE TABLE IF NOT EXISTS historical_demand (
    id INT AUTO_INCREMENT PRIMARY KEY,
    spare_part_id INT NOT NULL,
    demand_date DATE NOT NULL,
    quantity_used INT NOT NULL DEFAULT 0,
    machine_operating_hours DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    maintenance_events_count INT NOT NULL DEFAULT 0,
    data_source ENUM('demonstration', 'recorded') NOT NULL DEFAULT 'recorded',
    notes VARCHAR(255) DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_hist_demand_part FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE CASCADE,
    CONSTRAINT uq_hist_demand_part_date UNIQUE (spare_part_id, demand_date),
    CONSTRAINT chk_hist_demand_qty CHECK (quantity_used >= 0),
    INDEX idx_hist_demand_date (demand_date)
) ENGINE=InnoDB;

-- 6. Maintenance Records table
CREATE TABLE IF NOT EXISTS maintenance_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    machine_id INT NOT NULL,
    spare_part_id INT DEFAULT NULL,
    part_quantity_used INT NOT NULL DEFAULT 0,
    performed_by_user_id INT DEFAULT NULL,
    maintenance_type ENUM('Preventive', 'Corrective', 'Emergency', 'Inspection') NOT NULL,
    status ENUM('Scheduled', 'In Progress', 'Completed', 'Overdue', 'Cancelled') NOT NULL DEFAULT 'Scheduled',
    scheduled_date DATE NOT NULL,
    completed_date DATE DEFAULT NULL,
    operating_hours_at_service DECIMAL(12, 2) DEFAULT NULL,
    downtime_hours DECIMAL(6, 2) NOT NULL DEFAULT 0.00,
    cost DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    is_breakdown BOOLEAN NOT NULL DEFAULT FALSE,
    description TEXT NOT NULL,
    technician_notes TEXT DEFAULT NULL,
    is_demo_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_maint_machine FOREIGN KEY (machine_id) REFERENCES machines(id) ON DELETE CASCADE,
    CONSTRAINT fk_maint_part FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE SET NULL,
    CONSTRAINT fk_maint_user FOREIGN KEY (performed_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT chk_maint_values CHECK (part_quantity_used >= 0 AND downtime_hours >= 0 AND cost >= 0),
    INDEX idx_maint_machine_status (machine_id, status),
    INDEX idx_maint_scheduled (scheduled_date)
) ENGINE=InnoDB;

-- 7. Demand Predictions table
CREATE TABLE IF NOT EXISTS demand_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    spare_part_id INT NOT NULL,
    prediction_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    horizon_days INT NOT NULL,
    predicted_demand DECIMAL(10, 2) NOT NULL,
    suggested_reorder_qty INT NOT NULL DEFAULT 0,
    confidence_score DECIMAL(5, 2) DEFAULT NULL,
    model_name VARCHAR(80) NOT NULL,
    mae_score DECIMAL(10, 4) DEFAULT NULL,
    rmse_score DECIMAL(10, 4) DEFAULT NULL,
    r2_score DECIMAL(10, 4) DEFAULT NULL,
    forecast_basis ENUM('demonstration_data', 'validated_production_data') NOT NULL DEFAULT 'demonstration_data',
    training_samples INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_pred_part FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE CASCADE,
    CONSTRAINT chk_pred_horizon CHECK (horizon_days IN (7, 30, 90)),
    CONSTRAINT chk_pred_demand CHECK (predicted_demand >= 0 AND suggested_reorder_qty >= 0),
    INDEX idx_pred_part_horizon (spare_part_id, horizon_days, prediction_date)
) ENGINE=InnoDB;

-- 8. Recommendations table
CREATE TABLE IF NOT EXISTS recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    recommendation_type ENUM(
        'REORDER_PART',
        'MONITOR_STOCK',
        'SCHEDULE_MAINTENANCE',
        'IMMEDIATE_ATTENTION',
        'AVOID_OVERSTOCK'
    ) NOT NULL,
    severity ENUM('Critical', 'High', 'Medium', 'Low') NOT NULL DEFAULT 'Medium',
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    rationale TEXT NOT NULL,
    spare_part_id INT DEFAULT NULL,
    machine_id INT DEFAULT NULL,
    suggested_action VARCHAR(255) DEFAULT NULL,
    estimated_cost_impact DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    status ENUM('Active', 'Acknowledged', 'Resolved', 'Dismissed') NOT NULL DEFAULT 'Active',
    is_demo_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_rec_part FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE CASCADE,
    CONSTRAINT fk_rec_machine FOREIGN KEY (machine_id) REFERENCES machines(id) ON DELETE CASCADE,
    INDEX idx_rec_status_severity (status, severity)
) ENGINE=InnoDB;

-- 9. Purchase Requests table (Engineer -> Admin / Inventory Manager workflow)
CREATE TABLE IF NOT EXISTS purchase_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_number VARCHAR(40) NOT NULL,
    spare_part_id INT NOT NULL,
    machine_id INT DEFAULT NULL,
    requested_by_user_id INT NOT NULL,
    approved_by_user_id INT DEFAULT NULL,
    processed_by_user_id INT DEFAULT NULL,
    requested_quantity INT NOT NULL,
    estimated_cost DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    urgency ENUM('Critical', 'High', 'Medium', 'Low') NOT NULL DEFAULT 'Medium',
    status ENUM('Pending', 'Approved', 'Ordered', 'Fulfilled', 'Rejected') NOT NULL DEFAULT 'Pending',
    reason TEXT NOT NULL,
    admin_notes TEXT DEFAULT NULL,
    inventory_notes TEXT DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_pr_number UNIQUE (request_number),
    CONSTRAINT fk_pr_part FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE CASCADE,
    CONSTRAINT fk_pr_machine FOREIGN KEY (machine_id) REFERENCES machines(id) ON DELETE SET NULL,
    CONSTRAINT fk_pr_req_user FOREIGN KEY (requested_by_user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_pr_app_user FOREIGN KEY (approved_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_pr_proc_user FOREIGN KEY (processed_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT chk_pr_qty CHECK (requested_quantity > 0 AND estimated_cost >= 0),
    INDEX idx_pr_status_urgency (status, urgency)
) ENGINE=InnoDB;
