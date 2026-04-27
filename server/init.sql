CREATE DATABASE IF NOT EXISTS wendanganquan
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE wendanganquan;

CREATE TABLE IF NOT EXISTS users (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  openid VARCHAR(128) NOT NULL UNIQUE,
  unionid VARCHAR(128) NULL UNIQUE,
  nickname VARCHAR(100) NOT NULL,
  phone_masked VARCHAR(32) NULL,
  department VARCHAR(100) NULL,
  avatar VARCHAR(255) NULL,
  avatar_color VARCHAR(16) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS documents (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(255) NOT NULL,
  category VARCHAR(100) NOT NULL,
  summary TEXT NULL,
  file_key VARCHAR(255) NULL,
  cover_label VARCHAR(100) NULL,
  owner_id BIGINT NULL,
  owner_name VARCHAR(100) NULL,
  status ENUM('draft','published','offline') NOT NULL DEFAULT 'draft',
  watermark_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  require_wechat_login BOOLEAN NOT NULL DEFAULT TRUE,
  allow_forward BOOLEAN NOT NULL DEFAULT TRUE,
  access_start_at DATETIME NULL,
  access_end_at DATETIME NULL,
  visit_limit INT NULL,
  tags JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_documents_owner FOREIGN KEY (owner_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS share_links (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  document_id BIGINT NOT NULL,
  creator_user_id BIGINT NULL,
  token VARCHAR(128) NOT NULL UNIQUE,
  share_type ENUM('root','child') NOT NULL DEFAULT 'root',
  parent_share_id BIGINT NULL,
  root_share_id BIGINT NULL,
  expiry_at DATETIME NULL,
  visit_limit INT NULL,
  visit_count INT NOT NULL DEFAULT 0,
  conversion_count INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_share_links_document_id (document_id),
  INDEX idx_share_links_token (token),
  CONSTRAINT fk_share_links_document FOREIGN KEY (document_id) REFERENCES documents(id),
  CONSTRAINT fk_share_links_creator FOREIGN KEY (creator_user_id) REFERENCES users(id),
  CONSTRAINT fk_share_links_parent FOREIGN KEY (parent_share_id) REFERENCES share_links(id),
  CONSTRAINT fk_share_links_root FOREIGN KEY (root_share_id) REFERENCES share_links(id)
);

CREATE TABLE IF NOT EXISTS document_views (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  document_id BIGINT NOT NULL,
  share_id BIGINT NULL,
  viewer_user_id BIGINT NULL,
  opened_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  closed_at DATETIME NULL,
  duration_seconds INT NOT NULL DEFAULT 0,
  last_page INT NOT NULL DEFAULT 1,
  completed BOOLEAN NOT NULL DEFAULT FALSE,
  INDEX idx_document_views_document_id (document_id),
  INDEX idx_document_views_share_id (share_id),
  CONSTRAINT fk_document_views_document FOREIGN KEY (document_id) REFERENCES documents(id),
  CONSTRAINT fk_document_views_share FOREIGN KEY (share_id) REFERENCES share_links(id),
  CONSTRAINT fk_document_views_user FOREIGN KEY (viewer_user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS event_logs (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NULL,
  document_id BIGINT NULL,
  share_id BIGINT NULL,
  event_type ENUM('view_start','page_change','view_end','share_created','auth_success','auth_failed') NOT NULL,
  metadata_json JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_event_logs_document_id (document_id),
  INDEX idx_event_logs_share_id (share_id),
  CONSTRAINT fk_event_logs_user FOREIGN KEY (user_id) REFERENCES users(id),
  CONSTRAINT fk_event_logs_document FOREIGN KEY (document_id) REFERENCES documents(id),
  CONSTRAINT fk_event_logs_share FOREIGN KEY (share_id) REFERENCES share_links(id)
);
