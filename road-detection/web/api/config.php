<?php

define('DB_HOST', 'localhost');
define('DB_NAME', 'bromoweb_road_crack_detection');
define('DB_USER', 'root');
define('DB_PASS', '');
define('DB_CHARSET', 'utf8mb4');

define('CORS_ORIGIN', '*');
define('MAX_UPLOAD_SIZE', 100 * 1024 * 1024);
define('UPLOAD_DIR', __DIR__ . '/../uploads/');
define('ALLOWED_EXTENSIONS', ['mp4', 'avi', 'mov', 'mkv', 'jpg', 'jpeg', 'png']);

function json_response($data, $code = 200) {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
    exit;
}

function error_response($message, $code = 400) {
    json_response([
        'status' => 'error',
        'message' => $message,
    ], $code);
}

function success_response($data = []) {
    json_response(array_merge(['status' => 'success'], $data));
}

header('Access-Control-Allow-Origin: ' . CORS_ORIGIN);
header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Authorization');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit;
}

function get_db() {
    static $pdo = null;
    if ($pdo === null) {
        try {
            $dsn = "mysql:host=" . DB_HOST . ";dbname=" . DB_NAME . ";charset=" . DB_CHARSET;
            $pdo = new PDO($dsn, DB_USER, DB_PASS, [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::ATTR_EMULATE_PREPARES => false,
            ]);
        } catch (PDOException $e) {
            try {
                $alt_db = (DB_NAME === 'bromoweb_road_crack_detection') ? 'road_crack_detection' : 'bromoweb_road_crack_detection';
                $dsn_alt = "mysql:host=" . DB_HOST . ";dbname=" . $alt_db . ";charset=" . DB_CHARSET;
                $pdo = new PDO($dsn_alt, DB_USER, DB_PASS, [
                    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                    PDO::ATTR_EMULATE_PREPARES => false,
                ]);
            } catch (PDOException $e2) {
                error_response('Database connection failed: ' . $e->getMessage() . '. Pastikan MySQL di XAMPP aktif dan database sudah di-import.', 500);
            }
        }
    }
    return $pdo;
}
