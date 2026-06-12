CREATE TABLE IF NOT EXISTS seats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    schedule_id INT NOT NULL,
    seat_number VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'AVAILABLE',
    booking_id VARCHAR(50) DEFAULT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed seats for the initial schedules (schedule_ids: 1, 2, 3)
INSERT INTO seats (schedule_id, seat_number, status) VALUES
(1, 'A1', 'AVAILABLE'),
(1, 'A2', 'AVAILABLE'),
(1, 'A3', 'AVAILABLE'),
(1, 'A4', 'AVAILABLE'),
(1, 'B1', 'AVAILABLE'),
(1, 'B2', 'AVAILABLE'),

(2, 'A1', 'AVAILABLE'),
(2, 'A2', 'AVAILABLE'),
(2, 'B1', 'AVAILABLE'),
(2, 'B2', 'AVAILABLE'),

(3, 'A1', 'AVAILABLE'),
(3, 'A2', 'AVAILABLE'),
(3, 'A3', 'AVAILABLE'),
(3, 'B1', 'AVAILABLE'),
(3, 'B2', 'AVAILABLE');
