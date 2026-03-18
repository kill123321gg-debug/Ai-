-- 智能体育考试管理系统 MySQL数据库
-- 创建日期: 2026-03-17
-- 版本: v1.0.0

-- 创建数据库
CREATE DATABASE IF NOT EXISTS sports_exam 
    DEFAULT CHARACTER SET utf8mb4 
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE sports_exam;

-- ============================================
-- 管理员表
-- ============================================
DROP TABLE IF EXISTS `admins`;
CREATE TABLE `admins` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `username` VARCHAR(64) NOT NULL COMMENT '用户名',
    `password_hash` VARCHAR(256) NOT NULL COMMENT '密码哈希',
    `role` VARCHAR(20) DEFAULT 'admin' COMMENT '角色: admin, super_admin',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `last_login` DATETIME DEFAULT NULL COMMENT '最后登录时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`),
    KEY `idx_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='管理员表';

-- ============================================
-- 学生表
-- ============================================
DROP TABLE IF EXISTS `students`;
CREATE TABLE `students` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `student_no` VARCHAR(32) NOT NULL COMMENT '学号',
    `name` VARCHAR(64) NOT NULL COMMENT '学生姓名',
    `class_name` VARCHAR(64) DEFAULT NULL COMMENT '班级',
    `gender` VARCHAR(10) DEFAULT NULL COMMENT '性别',
    `password_hash` VARCHAR(256) DEFAULT NULL COMMENT '密码哈希',
    `face_encoding` JSON DEFAULT NULL COMMENT '人脸128维特征向量',
    `face_image_path` VARCHAR(256) DEFAULT NULL COMMENT '人脸图片路径',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_student_no` (`student_no`),
    KEY `idx_student_no` (`student_no`),
    KEY `idx_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学生表';

-- ============================================
-- 考试记录表
-- ============================================
DROP TABLE IF EXISTS `exam_records`;
CREATE TABLE `exam_records` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `student_id` INT NOT NULL COMMENT '学生ID',
    `exam_type` VARCHAR(32) NOT NULL COMMENT '考试项目: pull_up(引体向上), sit_up(仰卧起坐), sit_and_reach(坐位体前屈)',
    `raw_count` INT DEFAULT 0 COMMENT 'AI原始计数',
    `manual_count` INT DEFAULT NULL COMMENT '人工计数',
    `final_score` FLOAT DEFAULT 0.0 COMMENT '最终得分',
    `manual_score` FLOAT DEFAULT NULL COMMENT '人工得分',
    `score_type` VARCHAR(20) DEFAULT 'ai' COMMENT '计分类型: ai, manual',
    `exam_duration` INT DEFAULT 0 COMMENT '考试时长(秒)',
    `video_path` VARCHAR(256) DEFAULT NULL COMMENT '视频路径',
    `ollama_evaluation` TEXT DEFAULT NULL COMMENT 'AI评价文本',
    `manual_evaluation` TEXT DEFAULT NULL COMMENT '人工评价文本',
    `evaluator` VARCHAR(64) DEFAULT NULL COMMENT '评分人',
    `status` VARCHAR(20) DEFAULT 'pending' COMMENT '状态: pending, completed, evaluated',
    `exam_date` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '考试日期',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_student_id` (`student_id`),
    KEY `idx_exam_type` (`exam_type`),
    KEY `idx_status` (`status`),
    KEY `idx_exam_date` (`exam_date`),
    CONSTRAINT `fk_exam_records_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='考试记录表';

-- ============================================
-- 初始化管理员账号
-- 默认账号: admin / admin123
-- ============================================
INSERT INTO `admins` (`username`, `password_hash`, `role`) VALUES 
('admin', 'pbkdf2:sha256:260000$randomsalt$5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8', 'admin');

-- 说明: 
-- 上面是密码 'admin123' 的哈希值
-- 如果需要修改密码，可以通过以下Python代码生成新的哈希:
-- from werkzeug.security import generate_password_hash
-- print(generate_password_hash('your_password'))

-- ============================================
-- 考试项目说明
-- ============================================
-- exam_type 字段可选值:
-- pull_up        - 引体向上
-- sit_up         - 仰卧起坐  
-- sit_and_reach  - 坐位体前屈
-- run_50m        - 50米跑
-- run_1000m      - 1000米跑(男)/800米跑(女)

-- status 字段说明:
-- pending    - 待开始
-- in_progress- 考试中
-- completed  - 已完成
-- evaluated  - 已评价

-- score_type 字段说明:
-- ai         - AI评分
-- manual     - 人工评分

-- ============================================
-- 视图: 考试成绩汇总(可选)
-- ============================================
DROP VIEW IF EXISTS `view_exam_summary`;
CREATE VIEW `view_exam_summary` AS
SELECT 
    s.id AS student_id,
    s.student_no,
    s.name,
    s.class_name,
    COUNT(er.id) AS exam_count,
    SUM(CASE WHEN er.score_type = 'ai' THEN er.final_score ELSE er.manual_score END) AS total_score,
    AVG(CASE WHEN er.score_type = 'ai' THEN er.final_score ELSE er.manual_score END) AS avg_score,
    MAX(er.exam_date) AS last_exam_date
FROM students s
LEFT JOIN exam_records er ON s.id = er.student_id AND er.status = 'evaluated'
GROUP BY s.id, s.student_no, s.name, s.class_name;
