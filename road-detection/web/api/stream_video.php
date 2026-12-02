<?php
require_once __DIR__ . '/config.php';

$raw = $_GET['file'] ?? '';
$videoId = (int) ($_GET['video_id'] ?? 0);

$db = null;
try {
    $db = get_db();
} catch (Exception $e) {
}

if ($videoId > 0 && $db) {
    $stmt = $db->prepare("SELECT filename, original_name, file_path FROM videos WHERE id = :id");
    $stmt->execute([':id' => $videoId]);
    $vinfo = $stmt->fetch(PDO::FETCH_ASSOC);
    if ($vinfo) {
        if (empty($raw)) {
            $raw = $vinfo['original_name'] ?: $vinfo['filename'];
        }
    }
}

$raw = urldecode($raw);
$raw = basename($raw);

if (empty($raw)) {
    http_response_code(400);
    exit('Parameter file atau video_id tidak valid');
}

$search_dirs = [
    'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/road-detection/output/results/',
    __DIR__ . '/../output/results/',
    __DIR__ . '/../../output/results/',
    'D:/KULIAH SEMESTER 5/PRAKTIKUM PENGOLAHAN CITRA DIGITAL/',
    'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/perbaikan/',
];

$filepath = null;

foreach ($search_dirs as $dir) {
    $candidate = $dir . $raw;
    if (file_exists($candidate) && is_file($candidate)) {
        $filepath = realpath($candidate);
        break;
    }
}

if (!$filepath) {
    $stem = pathinfo($raw, PATHINFO_FILENAME);
    $stemClean = preg_replace('/_annotated$/', '', $stem);
    $annotatedCandidate = $stemClean . '_annotated.mp4';

    foreach ($search_dirs as $dir) {
        $cand = $dir . $annotatedCandidate;
        if (file_exists($cand) && is_file($cand)) {
            $filepath = realpath($cand);
            break;
        }
    }
}

if (!$filepath) {
    $stem = pathinfo($raw, PATHINFO_FILENAME);
    $stemClean = strtolower(preg_replace('/_annotated$/', '', $stem));
    foreach ($search_dirs as $dir) {
        if (!is_dir($dir)) continue;
        $files = scandir($dir);
        foreach ($files as $f) {
            if (str_ends_with(strtolower($f), '.mp4')) {
                $fLower = strtolower($f);
                if (strpos($fLower, $stemClean) !== false) {
                    $filepath = realpath($dir . $f);
                    break 2;
                }
            }
        }
    }
}

if (!$filepath || !file_exists($filepath)) {
    http_response_code(404);
    header('Content-Type: text/plain');
    exit('Video tidak ditemukan: ' . $raw);
}

$size   = filesize($filepath);
$start  = 0;
$end    = $size - 1;
$length = $size;

if (isset($_SERVER['HTTP_RANGE'])) {
    if (preg_match('/bytes=(\d+)-(\d*)/i', $_SERVER['HTTP_RANGE'], $m)) {
        $start  = (int) $m[1];
        $end    = ($m[2] !== '') ? (int) $m[2] : $size - 1;
        $end    = min($end, $size - 1);
        $length = $end - $start + 1;
        http_response_code(206);
        header("Content-Range: bytes $start-$end/$size");
    }
} else {
    http_response_code(200);
}

header('Content-Type: video/mp4');
header('Content-Length: ' . $length);
header('Accept-Ranges: bytes');
header('Cache-Control: no-cache, no-store, must-revalidate');

$fp = fopen($filepath, 'rb');
if (!$fp) {
    http_response_code(500);
    exit('Gagal membuka file video');
}

fseek($fp, $start);
$remaining = $length;
while ($remaining > 0 && !feof($fp) && !connection_aborted()) {
    $chunk = min(1048576, $remaining);
    echo fread($fp, $chunk);
    $remaining -= $chunk;
    flush();
}
fclose($fp);
