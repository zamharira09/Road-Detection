<?php
require_once __DIR__ . '/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'GET') {
    error_response('Method not allowed', 405);
}

$action = $_GET['action'] ?? '';

switch ($action) {
    case 'list':
        get_video_list();
        break;

    case 'detail':
        get_video_detail();
        break;

    default:
        if (isset($_GET['video_id'])) {
            get_video_detail();
        } else {
            get_video_list();
        }
}

function get_video_list() {
    $db = get_db();

    $page = max(1, (int) ($_GET['page'] ?? 1));
    $per_page = min(50, max(1, (int) ($_GET['per_page'] ?? 20)));
    $offset = ($page - 1) * $per_page;
    $status_filter = $_GET['status'] ?? '';
    $search = $_GET['search'] ?? '';

    $where = [];
    $params = [];

    if ($status_filter) {
        $where[] = 'v.status = :status';
        $params[':status'] = $status_filter;
    }

    if ($search) {
        $where[] = '(v.original_name LIKE :search OR v.location LIKE :search2)';
        $params[':search'] = "%{$search}%";
        $params[':search2'] = "%{$search}%";
    }

    $where_clause = $where ? 'WHERE ' . implode(' AND ', $where) : '';

    $count = $db->prepare("SELECT COUNT(*) as total FROM videos v {$where_clause}");
    $count->execute($params);
    $total = (int) $count->fetch()['total'];

    $stmt = $db->prepare("
        SELECT
            v.id, v.filename, v.original_name, v.file_size,
            v.duration, v.total_frames, v.location, v.status,
            v.uploaded_at, v.processed_at,
            COALESCE(s.total_retak, 0) as total_retak,
            COALESCE(s.total_lubang, 0) as total_lubang,
            COALESCE(s.total_tidak_rata, 0) as total_tidak_rata,
            COALESCE(s.total_normal, 0) as total_normal,
            COALESCE(s.avg_confidence, 0) as avg_confidence
        FROM videos v
        LEFT JOIN detection_summary s ON s.video_id = v.id
        {$where_clause}
        ORDER BY v.uploaded_at DESC
        LIMIT :limit OFFSET :offset
    ");

    foreach ($params as $k => $v) {
        $stmt->bindValue($k, $v);
    }
    $stmt->bindValue(':limit', $per_page, PDO::PARAM_INT);
    $stmt->bindValue(':offset', $offset, PDO::PARAM_INT);
    $stmt->execute();

    $videos = $stmt->fetchAll();

    success_response([
        'videos' => $videos,
        'pagination' => [
            'page' => $page,
            'per_page' => $per_page,
            'total' => $total,
            'total_pages' => ceil($total / $per_page),
        ],
    ]);
}

function get_video_detail() {
    $db = get_db();
    $video_id = (int) ($_GET['video_id'] ?? 0);

    if (!$video_id) {
        error_response('video_id is required');
    }

    $stmt = $db->prepare("
        SELECT v.*,
               COALESCE(s.total_retak, 0) as total_retak,
               COALESCE(s.total_lubang, 0) as total_lubang,
               COALESCE(s.total_tidak_rata, 0) as total_tidak_rata,
               COALESCE(s.total_normal, 0) as total_normal,
               COALESCE(s.frames_analyzed, 0) as frames_analyzed,
               COALESCE(s.avg_confidence, 0) as avg_confidence,
               COALESCE(s.analysis_time, 0) as analysis_time
        FROM videos v
        LEFT JOIN detection_summary s ON s.video_id = v.id
        WHERE v.id = :video_id
    ");
    $stmt->execute([':video_id' => $video_id]);
    $video = $stmt->fetch();

    if (!$video) {
        error_response('Video not found', 404);
    }

    $page = max(1, (int) ($_GET['page'] ?? 1));
    $per_page = min(100, max(1, (int) ($_GET['per_page'] ?? 50)));
    $offset = ($page - 1) * $per_page;
    $type_filter = $_GET['damage_type'] ?? '';

    $det_where = 'd.video_id = :video_id';
    $det_params = [':video_id' => $video_id];

    if ($type_filter) {
        $det_where .= ' AND d.damage_type = :damage_type';
        $det_params[':damage_type'] = $type_filter;
    }

    $det_count = $db->prepare("SELECT COUNT(*) as total FROM detections d WHERE {$det_where}");
    $det_count->execute($det_params);
    $total_detections = (int) $det_count->fetch()['total'];

    $det_stmt = $db->prepare("
        SELECT d.*
        FROM detections d
        WHERE {$det_where}
        ORDER BY d.frame_number ASC
        LIMIT :limit OFFSET :offset
    ");
    foreach ($det_params as $k => $v) {
        $det_stmt->bindValue($k, $v);
    }
    $det_stmt->bindValue(':limit', $per_page, PDO::PARAM_INT);
    $det_stmt->bindValue(':offset', $offset, PDO::PARAM_INT);
    $det_stmt->execute();
    $detections = $det_stmt->fetchAll();

    $log_stmt = $db->prepare("
        SELECT * FROM analysis_logs
        WHERE video_id = :video_id
        ORDER BY created_at ASC
    ");
    $log_stmt->execute([':video_id' => $video_id]);
    $logs = $log_stmt->fetchAll();

    success_response([
        'video' => $video,
        'detections' => $detections,
        'logs' => $logs,
        'pagination' => [
            'page' => $page,
            'per_page' => $per_page,
            'total' => $total_detections,
            'total_pages' => ceil($total_detections / $per_page),
        ],
    ]);
}
