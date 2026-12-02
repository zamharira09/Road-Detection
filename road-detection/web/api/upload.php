<?php
require_once __DIR__ . '/config.php';

$method = $_SERVER['REQUEST_METHOD'];
$input = json_decode(file_get_contents('php://input'), true);

if ($method !== 'POST') {
    error_response('Method not allowed', 405);
}

$action = $_POST['action'] ?? ($input['action'] ?? '');

try {
    switch ($action) {
        case 'create_video':
            handle_create_video($input);
            break;

        case 'add_detection':
            handle_add_detection($input);
            break;

        case 'batch_detections':
            handle_batch_detections($input);
            break;

        case 'update_status':
            handle_update_status($input);
            break;

        case 'update_summary':
            handle_update_summary($input);
            break;

        case 'upload_image':
            handle_upload_image();
            break;

        case 'delete_video':
            handle_delete_video($input);
            break;

        default:
            error_response('Unknown action: ' . $action);
    }
} catch (PDOException $e) {
    error_response('Database error: ' . $e->getMessage(), 500);
} catch (Exception $e) {
    error_response('Server error: ' . $e->getMessage(), 500);
}

function handle_create_video($data) {
    $db = get_db();

    $file_path_val = $data['file_path'] ?? $data['filename'] ?? '';

    $stmt = $db->prepare("
        INSERT INTO videos (filename, original_name, file_size, file_path, location, status)
        VALUES (:filename, :original_name, :file_size, :file_path, :location, 'pending')
    ");

    $stmt->execute([
        ':filename' => $data['filename'] ?? '',
        ':original_name' => $data['original_name'] ?? '',
        ':file_size' => $data['file_size'] ?? 0,
        ':file_path' => $file_path_val,
        ':location' => $data['location'] ?? '',
    ]);

    $video_id = $db->lastInsertId();

    $log = $db->prepare("
        INSERT INTO analysis_logs (video_id, stage, status, message)
        VALUES (:video_id, 'upload', 'start', 'Video uploaded')
    ");
    $log->execute([':video_id' => $video_id]);

    success_response([
        'video_id' => (int) $video_id,
        'message' => 'Video record created',
    ]);
}

function handle_add_detection($data) {
    $db = get_db();

    $stmt = $db->prepare("
        INSERT INTO detections
            (video_id, frame_number, timestamp_sec, damage_type,
             confidence, contour_area, bounding_box, severity)
        VALUES
            (:video_id, :frame_number, :timestamp_sec, :damage_type,
             :confidence, :contour_area, :bounding_box, :severity)
    ");

    $stmt->execute([
        ':video_id' => $data['video_id'],
        ':frame_number' => $data['frame_number'] ?? 0,
        ':timestamp_sec' => $data['timestamp_sec'] ?? 0,
        ':damage_type' => $data['damage_type'] ?? 'tidak_teridentifikasi',
        ':confidence' => $data['confidence'] ?? 0,
        ':contour_area' => $data['contour_area'] ?? 0,
        ':bounding_box' => $data['bounding_box'] ?? '[]',
        ':severity' => $data['severity'] ?? 'ringan',
    ]);

    success_response([
        'detection_id' => (int) $db->lastInsertId(),
        'message' => 'Detection added',
    ]);
}

function handle_batch_detections($data) {
    $video_id = (int) ($data['video_id'] ?? 0);
    $items = $data['detections'] ?? [];

    if (!$video_id || empty($items)) {
        error_response('video_id and detections array required', 400);
    }

    $db = get_db();
    $db->beginTransaction();

    $stmt = $db->prepare("
        INSERT INTO detections
            (video_id, frame_number, timestamp_sec, damage_type,
             confidence, contour_area, bounding_box, severity)
        VALUES
            (:video_id, :frame_number, :timestamp_sec, :damage_type,
             :confidence, :contour_area, :bounding_box, :severity)
    ");

    foreach ($items as $d) {
        $stmt->execute([
            ':video_id' => $video_id,
            ':frame_number' => $d['frame_number'] ?? 0,
            ':timestamp_sec' => $d['timestamp_sec'] ?? 0,
            ':damage_type' => $d['damage_type'] ?? 'tidak_teridentifikasi',
            ':confidence' => $d['confidence'] ?? 0,
            ':contour_area' => $d['contour_area'] ?? 0,
            ':bounding_box' => is_string($d['bounding_box'] ?? '') ? $d['bounding_box'] : json_encode($d['bounding_box'] ?? []),
            ':severity' => $d['severity'] ?? 'ringan',
        ]);
    }

    $db->commit();

    success_response([
        'message' => count($items) . ' detections added successfully',
        'count' => count($items)
    ]);
}

function handle_update_status($data) {
    $db = get_db();

    $allowed = ['pending', 'processing', 'done', 'error'];
    $status = $data['status'] ?? '';
    if (!in_array($status, $allowed)) {
        error_response('Invalid status: ' . $status);
    }

    $now_field = $status === 'done' ? 'processed_at = NOW(), ' : '';

    $stmt = $db->prepare("
        UPDATE videos
        SET status = :status, {$now_field}
            notes = COALESCE(NULLIF(:notes, ''), notes)
        WHERE id = :video_id
    ");

    $stmt->execute([
        ':status' => $status,
        ':video_id' => $data['video_id'],
        ':notes' => $data['notes'] ?? '',
    ]);

    $log = $db->prepare("
        INSERT INTO analysis_logs (video_id, stage, status, message)
        VALUES (:video_id, 'status_change', :status, :message)
    ");
    $log->execute([
        ':video_id' => $data['video_id'],
        ':status' => $status,
        ':message' => 'Status changed to: ' . $status,
    ]);

    success_response(['message' => 'Status updated to: ' . $status]);
}

function handle_update_summary($data) {
    $db = get_db();

    $stmt = $db->prepare("
        INSERT INTO detection_summary
            (video_id, total_frames, frames_analyzed, total_retak,
             total_lubang, total_tidak_rata, total_normal,
             avg_confidence, analysis_time)
        VALUES
            (:video_id, :total_frames, :frames_analyzed, :total_retak,
             :total_lubang, :total_tidak_rata, :total_normal,
             :avg_confidence, :analysis_time)
        ON DUPLICATE KEY UPDATE
            total_frames = VALUES(total_frames),
            frames_analyzed = VALUES(frames_analyzed),
            total_retak = VALUES(total_retak),
            total_lubang = VALUES(total_lubang),
            total_tidak_rata = VALUES(total_tidak_rata),
            total_normal = VALUES(total_normal),
            avg_confidence = VALUES(avg_confidence),
            analysis_time = VALUES(analysis_time),
            updated_at = NOW()
    ");

    $stmt->execute([
        ':video_id' => $data['video_id'],
        ':total_frames' => $data['total_frames'] ?? 0,
        ':frames_analyzed' => $data['frames_analyzed'] ?? 0,
        ':total_retak' => $data['total_retak'] ?? 0,
        ':total_lubang' => $data['total_lubang'] ?? 0,
        ':total_tidak_rata' => $data['total_tidak_rata'] ?? 0,
        ':total_normal' => $data['total_normal'] ?? 0,
        ':avg_confidence' => $data['avg_confidence'] ?? 0,
        ':analysis_time' => $data['analysis_time'] ?? 0,
    ]);

    success_response(['message' => 'Summary updated']);
}

function handle_upload_image() {
    if (!isset($_FILES['image'])) {
        error_response('No image file uploaded');
    }

    $file = $_FILES['image'];
    $video_id = $_POST['video_id'] ?? 0;
    $frame_number = $_POST['frame_number'] ?? 0;

    $ext = strtolower(pathinfo($file['name'], PATHINFO_EXTENSION));
    if (!in_array($ext, ['jpg', 'jpeg', 'png'])) {
        error_response('Invalid file type: ' . $ext);
    }

    if ($file['size'] > MAX_UPLOAD_SIZE) {
        error_response('File too large');
    }

    $upload_dir = UPLOAD_DIR . 'video_' . $video_id . '/';
    if (!is_dir($upload_dir)) {
        mkdir($upload_dir, 0755, true);
    }

    $filename = 'frame_' . str_pad($frame_number, 6, '0', STR_PAD_LEFT) . '.' . $ext;
    $filepath = $upload_dir . $filename;

    if (!move_uploaded_file($file['tmp_name'], $filepath)) {
        error_response('Failed to save file', 500);
    }

    if ($video_id && $frame_number) {
        $db = get_db();
        $stmt = $db->prepare("
            UPDATE detections
            SET frame_path = :path
            WHERE video_id = :video_id AND frame_number = :frame_number
        ");
        $stmt->execute([
            ':path' => $filepath,
            ':video_id' => $video_id,
            ':frame_number' => $frame_number,
        ]);
    }

    success_response([
        'filepath' => $filepath,
        'filename' => $filename,
        'message' => 'Image uploaded',
    ]);
}

function handle_delete_video($data) {
    $video_id = (int) ($data['video_id'] ?? ($data['id'] ?? 0));
    if (!$video_id) {
        error_response('Parameter video_id required');
    }
    $db = get_db();
    $stmt = $db->prepare("SELECT * FROM videos WHERE id = :id");
    $stmt->execute([':id' => $video_id]);
    $video = $stmt->fetch(PDO::FETCH_ASSOC);
    if (!$video) {
        error_response('Video not found', 404);
    }
    $del = $db->prepare("DELETE FROM videos WHERE id = :id");
    $del->execute([':id' => $video_id]);
    success_response([
        'deleted_id' => $video_id,
        'message' => 'Video deleted successfully',
    ]);
}
