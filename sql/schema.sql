-- 登高作业安全监管系统 MySQL 8.x 建表脚本
-- 注意：permit_no 允许为空，支持后填

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE IF NOT EXISTS team (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  leader_user_id BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_team_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS user (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  account VARCHAR(64) NOT NULL COMMENT '登录账号（唯一）',
  name VARCHAR(50) NOT NULL,
  mobile VARCHAR(20) NULL COMMENT '仅过渡期使用，建议迁移后置空',
  name_md5 CHAR(32) NULL COMMENT '姓名 MD5（用于脱敏检索）',
  mobile_md5 CHAR(32) NULL COMMENT '手机号 MD5（用于脱敏检索）',
  password_md5 CHAR(32) NOT NULL COMMENT '密码 MD5（建议再叠加盐值）',
  openid VARCHAR(100) NULL,
  unionid VARCHAR(100) NULL,
  role ENUM('ADMIN','SUPERVISOR','TEAM_LEADER','TEAM_MEMBER') NOT NULL DEFAULT 'TEAM_MEMBER',
  team_id BIGINT NULL,
  status ENUM('ACTIVE','INACTIVE') NOT NULL DEFAULT 'ACTIVE',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_user_account (account),
  KEY idx_user_team (team_id),
  KEY idx_user_mobile_md5 (mobile_md5),
  UNIQUE KEY uk_user_openid (openid),
  CONSTRAINT fk_user_team FOREIGN KEY (team_id) REFERENCES team(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS work_permit (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  permit_no VARCHAR(64) NULL COMMENT '作业票编号，支持后填',
  team_id BIGINT NOT NULL,
  work_site VARCHAR(255) NOT NULL,
  risk_level ENUM('LOW','MEDIUM','HIGH') NOT NULL DEFAULT 'LOW',
  status ENUM('DRAFT','IN_PROGRESS','WAITING_REVIEW','REVIEWED','CLOSED','ABNORMAL') NOT NULL DEFAULT 'DRAFT',
  planned_start DATETIME NULL,
  planned_end DATETIME NULL,
  start_time DATETIME NULL,
  end_time DATETIME NULL,
  closed_time DATETIME NULL,
  created_by BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  KEY idx_permit_status_start (status, start_time),
  KEY idx_permit_team_start (team_id, start_time),
  KEY idx_permit_permit_no (permit_no),
  CONSTRAINT fk_permit_team FOREIGN KEY (team_id) REFERENCES team(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS work_member (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  permit_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  duty VARCHAR(50) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_work_member_permit (permit_id),
  KEY idx_work_member_user (user_id),
  CONSTRAINT fk_work_member_permit FOREIGN KEY (permit_id) REFERENCES work_permit(id),
  CONSTRAINT fk_work_member_user FOREIGN KEY (user_id) REFERENCES user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS photo_record (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  permit_id BIGINT NOT NULL,
  phase ENUM('PROCESS','CLEANUP') NOT NULL,
  file_path VARCHAR(500) NOT NULL,
  captured_at DATETIME NULL,
  uploaded_by BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_photo_permit_phase (permit_id, phase),
  CONSTRAINT fk_photo_permit FOREIGN KEY (permit_id) REFERENCES work_permit(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ai_report (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  photo_id BIGINT NOT NULL,
  model_name VARCHAR(64) NOT NULL DEFAULT 'qwen-vl',
  score DECIMAL(5,2) NULL,
  risk_level ENUM('LOW','MEDIUM','HIGH') NOT NULL DEFAULT 'LOW',
  risk_tags JSON NULL,
  report_text TEXT NOT NULL,
  suggestion TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_ai_risk_created (risk_level, created_at),
  KEY idx_ai_photo (photo_id),
  CONSTRAINT fk_ai_photo FOREIGN KEY (photo_id) REFERENCES photo_record(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS alert_message (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  permit_id BIGINT NOT NULL,
  receiver_user_id BIGINT NOT NULL,
  alert_level ENUM('LOW','MEDIUM','HIGH') NOT NULL,
  content TEXT NOT NULL,
  is_read TINYINT(1) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_alert_permit (permit_id),
  KEY idx_alert_receiver_read (receiver_user_id, is_read),
  CONSTRAINT fk_alert_permit FOREIGN KEY (permit_id) REFERENCES work_permit(id),
  CONSTRAINT fk_alert_receiver FOREIGN KEY (receiver_user_id) REFERENCES user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS operation_log (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  permit_id BIGINT NOT NULL,
  action VARCHAR(100) NOT NULL,
  operator_id BIGINT NULL,
  operator_name VARCHAR(50) NULL,
  extra_json JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_op_permit_created (permit_id, created_at),
  CONSTRAINT fk_op_permit FOREIGN KEY (permit_id) REFERENCES work_permit(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE team
  ADD CONSTRAINT fk_team_leader_user FOREIGN KEY (leader_user_id) REFERENCES user(id);

SET FOREIGN_KEY_CHECKS = 1;
