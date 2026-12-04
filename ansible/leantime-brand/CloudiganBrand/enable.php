<?php

$pdo = new PDO(
    'mysql:host=' . getenv('LEAN_DB_HOST') . ';dbname=' . getenv('LEAN_DB_DATABASE') . ';charset=utf8mb4',
    getenv('LEAN_DB_USER'),
    getenv('LEAN_DB_PASSWORD'),
    [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]
);

$existing = $pdo->prepare('SELECT id FROM zp_plugins WHERE foldername = ?');
$existing->execute(['CloudiganBrand']);
if ($existing->fetchColumn()) {
    $pdo->prepare('UPDATE zp_plugins SET enabled = 1, format = ?, version = ? WHERE foldername = ?')
        ->execute(['folder', '1.0.0', 'CloudiganBrand']);
    echo "enabled\n";
    exit(0);
}

$pdo->prepare(
    'INSERT INTO zp_plugins (name, enabled, description, version, installdate, foldername, homepage, authors, license, format)
     VALUES (?, 1, ?, ?, UTC_TIMESTAMP(), ?, ?, ?, ?, ?)'
)->execute([
    'cloudigan/brand',
    'Cloudigan login page',
    '1.0.0',
    'CloudiganBrand',
    'https://cloudigan.net',
    '[{"name":"Cloudigan"}]',
    'proprietary',
    'folder',
]);

echo "inserted\n";

$cache = '/var/www/html/storage/framework/cache/installation/data';
if (is_dir($cache)) {
    $iterator = new RecursiveIteratorIterator(
        new RecursiveDirectoryIterator($cache, FilesystemIterator::SKIP_DOTS),
        RecursiveIteratorIterator::CHILD_FIRST
    );
    foreach ($iterator as $item) {
        $item->isDir() ? rmdir($item->getPathname()) : unlink($item->getPathname());
    }
    echo "cache-cleared\n";
}
