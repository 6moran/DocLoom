-- 测试库（仅首次初始化 volume 时执行）
SELECT 'CREATE DATABASE docloom_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'docloom_test')\gexec
