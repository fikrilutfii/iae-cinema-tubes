CREATE TABLE IF NOT EXISTS schedules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    movie_title VARCHAR(255) NOT NULL,
    showtime DATETIME NOT NULL,
    studio VARCHAR(50) NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO schedules (movie_title, showtime, studio, base_price) VALUES
('Doctor Strange in the Multiverse of Madness', '2026-06-15 14:00:00', 'Studio 1', 50000.00),
('Jurassic World Dominion', '2026-06-15 17:00:00', 'Studio 2', 45000.00),
('Top Gun: Maverick', '2026-06-15 20:00:00', 'Studio 1', 60000.00);
