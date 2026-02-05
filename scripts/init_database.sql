-- 医疗问答系统数据库初始化脚本
-- 创建数据库和表结构

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS medical_db;
USE medical_db;

-- 1. 患者表（用于登录验证）
CREATE TABLE IF NOT EXISTS patients (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '登录用户名',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希（PBKDF2-SHA256），不存明文密码',
    name VARCHAR(50) NOT NULL COMMENT '患者姓名',
    phone VARCHAR(20) COMMENT '联系电话（可选）',
    email VARCHAR(100) COMMENT '邮箱（可选）',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '建档时间',
    INDEX idx_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='患者信息表';

-- 2. 医生表
CREATE TABLE IF NOT EXISTS doctors (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '医生姓名',
    department_id INT COMMENT '所属科室编号',
    specialty VARCHAR(100) COMMENT '专业领域',
    license_number VARCHAR(20) COMMENT '医师资格证号',
    phone VARCHAR(20) COMMENT '联系电话',
    hire_date DATE COMMENT '入职日期',
    INDEX idx_department (department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='医生信息表';

-- 3. 科室表
CREATE TABLE IF NOT EXISTS departments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '科室名称',
    floor INT COMMENT '所在楼层',
    head_doctor VARCHAR(50) COMMENT '科室主任',
    established_date DATE COMMENT '成立日期'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='科室表';

-- 4. 病历表
CREATE TABLE IF NOT EXISTS medical_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT NOT NULL COMMENT '患者编号',
    doctor_id INT COMMENT '医生编号',
    department_id INT COMMENT '科室编号',
    chief_complaint TEXT COMMENT '主诉',
    diagnosis TEXT COMMENT '诊断结果',
    treatment_plan TEXT COMMENT '治疗方案',
    visit_date DATE COMMENT '就诊日期',
    fee DECIMAL(10, 2) COMMENT '诊疗费用',
    INDEX idx_patient (patient_id),
    INDEX idx_doctor (doctor_id),
    INDEX idx_department (department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='病历表';

-- 5. 药品表
CREATE TABLE IF NOT EXISTS medicines (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL COMMENT '药品名称',
    type VARCHAR(50) COMMENT '药品类型',
    manufacturer VARCHAR(100) COMMENT '生产厂家',
    unit_price DECIMAL(10, 2) COMMENT '单价',
    stock_quantity INT DEFAULT 0 COMMENT '库存数量',
    prescription_required BOOLEAN DEFAULT TRUE COMMENT '是否需要处方'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='药品表';

-- 6. 处方表
CREATE TABLE IF NOT EXISTS prescriptions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    record_id INT NOT NULL COMMENT '病历编号',
    medicine_id INT NOT NULL COMMENT '药品编号',
    dosage VARCHAR(100) COMMENT '用药剂量',
    frequency VARCHAR(50) COMMENT '用药频率',
    duration_days INT COMMENT '用药天数',
    INDEX idx_record (record_id),
    INDEX idx_medicine (medicine_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='处方表';

-- 插入示例数据
-- 1. 测试用户建议由 scripts/init_database.py 生成 PBKDF2-SHA256 哈希后插入
-- （避免在 .sql 中写死明文密码或哈希串）

-- 2. 插入科室数据
INSERT INTO departments (name, floor, head_doctor, established_date) VALUES
('内科', 1, '张主任', '2020-01-01'),
('外科', 2, '李主任', '2020-01-01'),
('儿科', 3, '王主任', '2020-01-01'),
('急诊科', 1, '赵主任', '2020-01-01');

-- 3. 插入医生数据
INSERT INTO doctors (name, department_id, specialty, license_number, phone, hire_date) VALUES
('张医生', 1, '心血管内科', 'YS001', '13900139001', '2020-01-15'),
('李医生', 2, '普外科', 'YS002', '13900139002', '2020-02-01'),
('王医生', 3, '小儿内科', 'YS003', '13900139003', '2020-03-01'),
('赵医生', 4, '急诊医学', 'YS004', '13900139004', '2020-04-01');

-- 4. 插入药品数据
INSERT INTO medicines (name, type, manufacturer, unit_price, stock_quantity, prescription_required) VALUES
('阿莫西林胶囊', '抗生素', 'XX制药', 25.50, 500, TRUE),
('布洛芬缓释胶囊', '解热镇痛药', 'YY制药', 18.00, 300, FALSE),
('复方甘草片', '止咳药', 'ZZ制药', 12.50, 200, TRUE);

-- 7. 对话会话表（用于对话历史左侧栏）
CREATE TABLE IF NOT EXISTS chat_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '患者/用户ID',
    title VARCHAR(200) NOT NULL DEFAULT '新对话' COMMENT '会话标题',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话会话表';

-- 8. 对话消息表
CREATE TABLE IF NOT EXISTS chat_messages (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL COMMENT '会话ID',
    role VARCHAR(20) NOT NULL COMMENT 'user|assistant',
    content TEXT NOT NULL COMMENT '消息内容',
    thinking_steps TEXT COMMENT '助手消息的思考过程JSON(仅assistant)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session_id (session_id),
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话消息表';
