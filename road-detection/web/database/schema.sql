CREATE DATABASE IF NOT EXISTS bromoweb_road_crack_detection
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE bromoweb_road_crack_detection;

CREATE TABLE IF NOT EXISTS videos (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    filename        VARCHAR(255) NOT NULL,
    original_name   VARCHAR(255) NOT NULL,
    file_path       TEXT DEFAULT '',
    file_size       BIGINT DEFAULT 0,
    duration        FLOAT DEFAULT 0 COMMENT 'Durasi video dalam detik',
    total_frames    INT DEFAULT 0,
    location        VARCHAR(500) DEFAULT NULL COMMENT 'Lokasi pengambilan video',
    notes           TEXT DEFAULT NULL,
    status          ENUM('pending','processing','done','error') DEFAULT 'pending',
    uploaded_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    processed_at    DATETIME DEFAULT NULL,
    INDEX idx_status (status),
    INDEX idx_uploaded (uploaded_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS detections (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    video_id        INT NOT NULL,
    frame_number    INT NOT NULL,
    timestamp_sec   FLOAT DEFAULT 0 COMMENT 'Waktu frame dalam video',
    damage_type     ENUM('retak','lubang','tidak_rata','open_manhole','normal','tidak_teridentifikasi') NOT NULL,
    confidence      FLOAT DEFAULT 0 COMMENT 'Skor kepercayaan 0-1',
    contour_area    FLOAT DEFAULT 0 COMMENT 'Luas area kontur dalam pixel',
    bounding_box    JSON DEFAULT NULL COMMENT 'ROI: {x,y,w,h}',
    severity        ENUM('ringan','sedang','berat') DEFAULT 'ringan',
    frame_path      VARCHAR(500) DEFAULT NULL COMMENT 'Path frame asli',
    result_path     VARCHAR(500) DEFAULT NULL COMMENT 'Path hasil annotasi',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    INDEX idx_video (video_id),
    INDEX idx_type (damage_type),
    INDEX idx_severity (severity)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS analysis_logs (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    video_id        INT NOT NULL,
    stage           VARCHAR(100) NOT NULL COMMENT 'Tahapan proses',
    status          ENUM('start','success','error') DEFAULT 'start',
    message         TEXT DEFAULT NULL,
    duration_ms     INT DEFAULT 0 COMMENT 'Durasi tahap dalam ms',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    INDEX idx_video_stage (video_id, stage)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS detection_summary (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    video_id        INT NOT NULL UNIQUE,
    total_frames    INT DEFAULT 0,
    frames_analyzed INT DEFAULT 0,
    total_retak     INT DEFAULT 0,
    total_lubang    INT DEFAULT 0,
    total_tidak_rata INT DEFAULT 0,
    total_normal    INT DEFAULT 0,
    avg_confidence  FLOAT DEFAULT 0,
    analysis_time   FLOAT DEFAULT 0 COMMENT 'Total waktu analisis (detik)',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
) ENGINE=InnoDB;

DELIMITER //
CREATE TRIGGER IF NOT EXISTS trg_after_insert_detection
AFTER INSERT ON detections
FOR EACH ROW
BEGIN
    INSERT INTO detection_summary (video_id, total_frames, frames_analyzed)
    VALUES (NEW.video_id, 0, 1)
    ON DUPLICATE KEY UPDATE
        frames_analyzed = frames_analyzed + 1,
        total_retak = CASE WHEN NEW.damage_type = 'retak' THEN total_retak + 1 ELSE total_retak END,
        total_lubang = CASE WHEN NEW.damage_type = 'lubang' THEN total_lubang + 1 ELSE total_lubang END,
        total_tidak_rata = CASE WHEN NEW.damage_type = 'tidak_rata' THEN total_tidak_rata + 1 ELSE total_tidak_rata END,
        total_normal = CASE WHEN NEW.damage_type = 'normal' THEN total_normal + 1 ELSE total_normal END;
END//
DELIMITER ;
