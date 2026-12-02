<?php
require_once __DIR__ . '/config.php';

$endpoints = [
    'upload.php' => [
        'POST' => 'Upload video, create video record, add detections, update status',
    ],
    'get_results.php' => [
        'GET' => 'Get video list, get detection results by video_id',
    ],
    'get_stats.php' => [
        'GET' => 'Get dashboard statistics',
    ],
];

success_response([
    'app' => 'Road Crack Detection API',
    'version' => '1.0.0',
    'status' => 'running',
    'endpoints' => $endpoints,
]);
