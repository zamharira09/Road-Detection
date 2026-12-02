<?php
require_once __DIR__ . '/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'GET') {
    error_response('Method not allowed', 405);
}

$db = get_db();

$total_videos = 0;
try {
    $total_videos = (int) $db->query("SELECT COUNT(*) as c FROM videos")->fetch()['c'];
} catch (Exception $e) {}

$by_status = [];
try {
    $by_status = $db->query("
        SELECT status, COUNT(*) as count
        FROM videos
        GROUP BY status
    ")->fetchAll();
} catch (Exception $e) {}

$total_detections = 0;
try {
    $total_detections = (int) $db->query("SELECT COUNT(*) as c FROM detections")->fetch()['c'];
} catch (Exception $e) {}

$by_type = [];
try {
    $by_type = $db->query("
        SELECT damage_type, COUNT(*) as count
        FROM detections
        GROUP BY damage_type
        ORDER BY count DESC
    ")->fetchAll();
} catch (Exception $e) {}

$by_severity = [];
try {
    $by_severity = $db->query("
        SELECT severity, COUNT(*) as count
        FROM detections
        WHERE severity IS NOT NULL
        GROUP BY severity
        ORDER BY FIELD(severity, 'ringan', 'sedang', 'berat')
    ")->fetchAll();
} catch (Exception $e) {}

$recent = [];
try {
    $recent = $db->query("
        SELECT v.id, v.original_name, v.status, v.uploaded_at,
               COALESCE(v.location, 'Ruas Jalan Utama') as location,
               COALESCE(v.duration, 30) as duration,
               COALESCE(s.total_retak, d.retak_count, 0) as total_retak,
               COALESCE(s.total_lubang, d.lubang_count, 0) as total_lubang,
               COALESCE(s.total_tidak_rata, d.tidak_rata_count, 0) as total_tidak_rata,
               COALESCE(
                   s.total_retak + s.total_lubang + s.total_tidak_rata,
                   d.total_count,
                   0
               ) as total_damage
        FROM videos v
        LEFT JOIN detection_summary s ON s.video_id = v.id
        LEFT JOIN (
            SELECT video_id,
                   COUNT(*) as total_count,
                   SUM(CASE WHEN damage_type = 'retak' THEN 1 ELSE 0 END) as retak_count,
                   SUM(CASE WHEN damage_type = 'lubang' THEN 1 ELSE 0 END) as lubang_count,
                   SUM(CASE WHEN damage_type = 'tidak_rata' THEN 1 ELSE 0 END) as tidak_rata_count
            FROM detections
            GROUP BY video_id
        ) d ON d.video_id = v.id
        ORDER BY v.uploaded_at DESC
        LIMIT 10
    ")->fetchAll();
} catch (Exception $e) {
    try {
        $recent = $db->query("
            SELECT id, original_name, status, uploaded_at,
                   'Ruas Jalan Utama' as location, 30 as duration,
                   0 as total_retak, 0 as total_lubang, 0 as total_tidak_rata, 0 as total_damage
            FROM videos
            ORDER BY uploaded_at DESC
            LIMIT 10
        ")->fetchAll();
    } catch (Exception $e2) {
        $recent = [];
    }
}

$avg_confidence = 0;
try {
    $avg_confidence = (float) $db->query("
        SELECT COALESCE(AVG(confidence), 0) as avg_conf
        FROM detections
        WHERE damage_type != 'normal' AND damage_type != 'tidak_teridentifikasi'
    ")->fetch()['avg_conf'];
} catch (Exception $e) {}

$trend = [];
try {
    $trend = $db->query("
        SELECT DATE(d.created_at) as date, d.damage_type, COUNT(*) as count
        FROM detections d
        WHERE d.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
        GROUP BY DATE(d.created_at), d.damage_type
        ORDER BY date ASC
    ")->fetchAll();
} catch (Exception $e) {}

success_response([
    'stats' => [
        'total_videos' => (int) $total_videos,
        'total_detections' => (int) $total_detections,
        'avg_confidence' => round((float) $avg_confidence, 3),
        'videos_by_status' => $by_status,
        'detections_by_type' => $by_type,
        'detections_by_severity' => $by_severity,
    ],
    'recent_videos' => $recent,
    'trend_30_days' => $trend,
]);
