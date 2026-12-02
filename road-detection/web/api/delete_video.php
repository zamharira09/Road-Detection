<?php
require_once __DIR__ . '/config.php';

$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
$id = 0;

if ($method === 'POST') {
    $input = json_decode(file_get_contents('php://input'), true);
    $id = (int) ($input['id'] ?? ($_POST['id'] ?? 0));
} else {
    $id = (int) ($_GET['id'] ?? 0);
}

if (!$id) {
    error_response('Parameter id video harus disertakan', 400);
}

try {
    $db = get_db();

    $stmt = $db->prepare("SELECT * FROM videos WHERE id = :id");
    $stmt->execute([':id' => $id]);
    $video = $stmt->fetch(PDO::FETCH_ASSOC);

    if (!$video) {
        error_response('Video dengan ID #' . $id . ' tidak ditemukan di database', 404);
    }

    $videoName = $video['original_name'] ?: $video['filename'];

    $del = $db->prepare("DELETE FROM videos WHERE id = :id");
    $del->execute([':id' => $id]);

    success_response([
        'deleted_id' => $id,
        'deleted_name' => $videoName,
        'message' => 'Video "' . $videoName . '" (ID: ' . $id . ') berhasil dihapus beserta seluruh data analisisnya.'
    ]);

} catch (PDOException $e) {
    error_response('Database error: ' . $e->getMessage(), 500);
} catch (Exception $e) {
    error_response('Server error: ' . $e->getMessage(), 500);
}
