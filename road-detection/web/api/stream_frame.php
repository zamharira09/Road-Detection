<?php

$videoParam = $_GET['video'] ?? $_GET['file'] ?? '';
$videoParam = urldecode($videoParam);
$videoId    = (int)($_GET['video_id'] ?? 0);
$frame      = isset($_GET['frame']) ? (int)$_GET['frame'] : -1;

if ($frame < 0 && preg_match('/result_0*(\d+)\.jpg/i', basename($videoParam), $m)) {
    $frame = (int)$m[1];
}

$cacheDir = 'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/road-detection/output/results/cache_frames/';
if (!is_dir($cacheDir)) {
    @mkdir($cacheDir, 0777, true);
}

if (!empty($videoParam) || $videoId > 0) {
    $rawBase = basename($videoParam);
    $stem = pathinfo($rawBase, PATHINFO_FILENAME);
    $stemClean = preg_replace('/_annotated$/', '', $stem);

    if (preg_match('/^result_\d+$/i', $stemClean)) {
        $stemClean = '';
    }

    $targetFrame = ($frame >= 0) ? $frame : 0;

    $cacheCandidates = [];
    if (!empty($stemClean)) {
        $cacheCandidates[] = $cacheDir . $stemClean . '_frame_' . $targetFrame . '.jpg';
        $cacheCandidates[] = $cacheDir . str_replace(' ', '_', $stemClean) . '_frame_' . $targetFrame . '.jpg';
    }
    if ($videoId > 0) {
        $cacheCandidates[] = $cacheDir . 'video_' . $videoId . '_frame_' . $targetFrame . '.jpg';
    }

    foreach ($cacheCandidates as $cc) {
        if (file_exists($cc) && filesize($cc) > 0) {
            header('Content-Type: image/jpeg');
            header('Content-Length: ' . filesize($cc));
            header('Cache-Control: public, max-age=86400');
            readfile($cc);
            exit;
        }
    }

    $search_dirs = [
        'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/road-detection/output/results/',
        __DIR__ . '/../output/results/',
        __DIR__ . '/../../output/results/',
        'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/perbaikan/',
    ];

    $videoPath = null;
    $possibleVideoNames = [];
    if (!empty($stemClean)) {
        $possibleVideoNames[] = $stemClean . '_annotated.mp4';
        $possibleVideoNames[] = $rawBase;
        $possibleVideoNames[] = $stemClean . '.mp4';
        $possibleVideoNames[] = $stemClean . '.avi';
    }

    foreach ($search_dirs as $dir) {
        foreach ($possibleVideoNames as $pName) {
            $cand = $dir . $pName;
            if (file_exists($cand) && is_file($cand)) {
                $videoPath = realpath($cand);
                break 2;
            }
        }
    }

    if ($videoPath) {
        $cacheOut = !empty($stemClean) 
            ? ($cacheDir . $stemClean . '_frame_' . $targetFrame . '.jpg')
            : ($cacheDir . 'video_' . $videoId . '_frame_' . $targetFrame . '.jpg');

        $extractor = 'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/road-detection/desktop_app/extract_frame.py';
        if (file_exists($extractor)) {
            $cmd = 'python ' . escapeshellarg($extractor) . 
                   ' --video ' . escapeshellarg($videoPath) . 
                   ' --frame ' . (int)$targetFrame . 
                   ' --output ' . escapeshellarg($cacheOut);
            @exec($cmd);

            if (file_exists($cacheOut) && filesize($cacheOut) > 0) {
                header('Content-Type: image/jpeg');
                header('Content-Length: ' . filesize($cacheOut));
                header('Cache-Control: public, max-age=86400');
                readfile($cacheOut);
                exit;
            }
        }
    }
}

$search_dirs = [
    'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/road-detection/output/results/',
    __DIR__ . '/../output/results/',
    __DIR__ . '/../../output/results/',
    'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/road-detection/output/frames/',
    'D:/KULIAH SEMESTER 5/analisi kerusakan jalan/perbaikan/',
];

$raw = basename($videoParam);
$filepath = null;
if (!empty($raw)) {
    foreach ($search_dirs as $dir) {
        $candidate = $dir . $raw;
        if (file_exists($candidate) && is_file($candidate)) {
            $filepath = realpath($candidate);
            break;
        }
    }
}

if ($filepath && file_exists($filepath)) {
    header('Content-Type: image/jpeg');
    header('Content-Length: ' . filesize($filepath));
    header('Cache-Control: public, max-age=86400');
    readfile($filepath);
    exit;
}

header('Content-Type: image/svg+xml');
echo '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="340" viewBox="0 0 600 340"><rect fill="#1e293b" width="600" height="340"/><text fill="#94a3b8" font-family="sans-serif" font-size="16" x="50%" y="45%" text-anchor="middle">Frame Bukti Deteksi</text><text fill="#38bdf8" font-family="sans-serif" font-size="20" font-weight="bold" x="50%" y="58%" text-anchor="middle">' . htmlspecialchars($raw ?: ('Frame #' . $frame)) . '</text></svg>';
exit;
