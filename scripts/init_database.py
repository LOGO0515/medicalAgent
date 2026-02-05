"""
数据库初始化脚本
创建数据库表结构和插入示例数据
"""
import sys
import os
from pathlib import Path
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

# 加载环境变量
project_root = Path(__file__).parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)

# 添加项目根目录到 sys.path，保证可导入 src.*
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.utils.passwords import hash_password

# 从环境变量读取数据库配置
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "medical_db")

def _ensure_seed_users(conn, cursor):
    """
    创建 3 个测试用户（如果不存在）。
    - admin / admin123
    - test / test123
    - user1 / user123
    """
    seed_users = [
        ("admin", "admin123", "管理员", "13800138000", "admin@example.com"),
        ("test", "test123", "测试用户", "13800138001", "test@example.com"),
        ("user1", "user123", "用户一", "13800138002", "user1@example.com"),
    ]

    for username, pwd, name, phone, email in seed_users:
        cursor.execute("SELECT id FROM patients WHERE username=%s LIMIT 1", (username,))
        row = cursor.fetchone()
        if row:
            print(f"⏭️  测试用户已存在: {username}")
            continue

        pwd_hash = hash_password(pwd)
        cursor.execute(
            """
            INSERT INTO patients (username, password_hash, name, phone, email)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (username, pwd_hash, name, phone, email),
        )
        conn.commit()
        print(f"✅ 创建测试用户: {username}")


def init_database():
    """初始化数据库"""
    print("开始初始化数据库...")
    print(f"数据库配置: {MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}")
    
    # 读取SQL文件
    sql_file = Path(__file__).parent / "init_database.sql"
    if not sql_file.exists():
        print(f"错误：SQL文件不存在: {sql_file}")
        return
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    # 连接数据库
    conn = None
    cursor = None
    
    try:
        # 先连接到MySQL服务器（不指定数据库），用于创建数据库
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD
        )
        cursor = conn.cursor()
        
        # 创建数据库（如果不存在）
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DATABASE}")
        print(f"✅ 数据库 {MYSQL_DATABASE} 已准备就绪")
        
        # 关闭连接，重新连接到指定数据库
        cursor.close()
        conn.close()
        
        # 连接到指定数据库
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
        cursor = conn.cursor()
        
        # 移除注释行和空行，分割SQL语句
        statements = []
        current_statement = []
        
        for line in sql_content.split('\n'):
            line = line.strip()
            # 跳过注释行和空行
            if line and not line.startswith('--') and not line.startswith('#'):
                # 跳过CREATE DATABASE和USE语句（已处理）
                if line.upper().startswith('CREATE DATABASE') or line.upper().startswith('USE '):
                    continue
                current_statement.append(line)
                # 如果行以分号结尾，说明是一个完整的语句
                if line.endswith(';'):
                    statement = ' '.join(current_statement).rstrip(';').strip()
                    if statement:
                        statements.append(statement)
                    current_statement = []
        
        # 处理最后一个语句（如果没有分号）
        if current_statement:
            statement = ' '.join(current_statement).strip()
            if statement:
                statements.append(statement)
        
        success_count = 0
        error_count = 0
        
        for statement in statements:
            if not statement:
                continue
            
            try:
                cursor.execute(statement)
                
                # 判断是否是修改数据的语句
                if any(keyword in statement.upper() for keyword in ['INSERT', 'UPDATE', 'DELETE', 'ALTER', 'DROP']):
                    conn.commit()
                    affected_rows = cursor.rowcount
                    if statement.upper().startswith('INSERT'):
                        print(f"✅ 插入数据，影响行数: {affected_rows}")
                    else:
                        print(f"✅ 执行成功，影响行数: {affected_rows}")
                elif statement.upper().startswith('CREATE'):
                    conn.commit()
                    # 提取表名
                    parts = statement.split()
                    if len(parts) >= 3:
                        table_name = parts[2].split('(')[0].strip('`')
                        print(f"✅ 创建表: {table_name}")
                    else:
                        print(f"✅ 创建成功")
                else:
                    print(f"✅ 执行成功")
                
                success_count += 1
                
            except Error as e:
                error_count += 1
                conn.rollback()
                print(f"❌ SQL执行错误: {str(e)}")
                print(f"   语句: {statement[:100]}...")
            except Exception as e:
                error_count += 1
                conn.rollback()
                print(f"❌ 执行异常: {str(e)}")
                print(f"   语句: {statement[:100]}...")
        
        # 创建测试用户（用 Argon2 哈希）
        if error_count == 0:
            try:
                _ensure_seed_users(conn, cursor)
            except Exception as e:
                error_count += 1
                print(f"❌ 创建测试用户失败: {e}")

        print(f"\n初始化完成！成功: {success_count}, 失败: {error_count}")
        if error_count == 0:
            print("\n✅ 数据库初始化成功！")
            print("\n测试用户账号：")
            print("  用户名: admin, 密码: admin123")
            print("  用户名: test, 密码: test123")
            print("  用户名: user1, 密码: user123")
    
    except Error as e:
        print(f"❌ 数据库连接错误: {str(e)}")
        print("请检查数据库配置和连接信息")
    except Exception as e:
        print(f"❌ 未知错误: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    init_database()
