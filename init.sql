CREATE TABLE IF NOT EXISTS tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    priority INT DEFAULT 2,
    label VARCHAR(50),
    duration_minutes INT DEFAULT 30,
    
    time_preference VARCHAR(50),
    deadline DATETIME,
    is_fixed BOOLEAN DEFAULT FALSE,
    
    start_time DATETIME NULL,
    end_time DATETIME NULL,
    
    status ENUM('pending', 'proposed', 'confirmed', 'completed') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO tasks (title, priority, label, duration_minutes, status) 
VALUES ('Học Python cơ bản', 3, 'Study', 120, 'pending');