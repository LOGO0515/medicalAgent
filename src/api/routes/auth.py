"""
认证路由
处理登录、注册等认证相关请求
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from ...services.database.sql_service import SQLService
from ...services.external.email_service import send_verification_code as do_send_verification_code, verify_code
import json
import re
from ...utils.passwords import hash_password, verify_password

router = APIRouter()


class LoginRequest(BaseModel):
    """登录请求模型"""
    userName: str = Field(..., description="用户名")
    passWord: str = Field(..., description="密码")


class SendCodeRequest(BaseModel):
    """发送验证码请求"""
    email: str = Field(..., description="邮箱")


class RegisterRequest(BaseModel):
    """注册请求模型"""
    userName: str = Field(..., description="用户名")
    passWord: str = Field(..., description="密码")
    name: str = Field(..., description="姓名")
    email: str = Field(..., description="邮箱（必填）")
    verificationCode: str = Field(..., description="邮箱验证码")
    phone: str = Field(None, description="联系电话")


class LoginResponse(BaseModel):
    """登录响应模型"""
    code: int = Field(..., description="状态码")
    msg: str = Field(..., description="消息")
    data: str = Field(..., description="用户ID或错误信息")


class RegisterResponse(BaseModel):
    """注册响应模型"""
    code: int = Field(..., description="状态码")
    msg: str = Field(..., description="消息")
    data: str = Field(..., description="用户ID或错误信息")


class SendCodeResponse(BaseModel):
    """发送验证码响应"""
    code: int = Field(..., description="状态码")
    msg: str = Field(..., description="消息")


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    登录接口
    
    Args:
        request: 登录请求
        
    Returns:
        登录响应
    """
    try:
        username = request.userName.replace("'", "''").strip()
        password = (request.passWord or "").strip()

        if not username or not password:
            return LoginResponse(code=500, msg="登录失败", data="用户名或密码不能为空")

        # 先按用户名取出 password_hash，再做 Argon2 校验（避免明文比对）
        sql = (
            "SELECT id, username, name, email, password_hash "
            f"FROM patients WHERE username = '{username}' "
            "LIMIT 1"
        )
        result = SQLService.execute_query(sql)

        if not result or "查询未返回任何结果" in result:
            return LoginResponse(code=500, msg="登录失败", data="用户名或密码错误")
        if "错误" in result:
            # 把 SQL 错误透出到 data，便于调试
            return LoginResponse(code=500, msg="登录失败", data=result)

        # SQLService 返回的是 str(list[dict])，这里用正则提取 id / password_hash
        user_id_match = re.search(r"'id':\s*(\d+)", result)
        if not user_id_match:
            return LoginResponse(code=500, msg="登录失败", data="解析用户信息失败")

        pwd_hash_match = re.search(r"'password_hash':\s*'([^']*)'", result)
        if not pwd_hash_match:
            return LoginResponse(code=500, msg="登录失败", data="用户密码信息缺失，请重新初始化数据库或重置密码")

        password_hash = pwd_hash_match.group(1)
        if not verify_password(password_hash, password):
            return LoginResponse(code=500, msg="登录失败", data="用户名或密码错误")

        return LoginResponse(code=200, msg="登录成功", data=user_id_match.group(1))

    except Exception as e:
        # 让后端控制台能看到真实异常
        print(f"❌ /api/login 发生异常: {e}")
        raise HTTPException(status_code=500, detail=f"登录失败: {str(e)}")


@router.post("/send_verification_code", response_model=SendCodeResponse)
async def send_verification_code(request: SendCodeRequest):
    """向注册邮箱发送验证码（使用 .env 中的 email_host / email_user / email_password）"""
    try:
        email = (request.email or "").strip()
        if not email or "@" not in email:
            return SendCodeResponse(code=500, msg="请输入有效的邮箱地址")
        ok, msg = do_send_verification_code(email)
        return SendCodeResponse(code=200 if ok else 500, msg=msg)
    except Exception as e:
        print(f"❌ /api/send_verification_code 异常: {e}")
        return SendCodeResponse(code=500, msg=str(e))


@router.post("/register", response_model=RegisterResponse)
async def register(request: RegisterRequest):
    """
    注册接口（需先获取邮箱验证码）
    
    Args:
        request: 注册请求
        
    Returns:
        注册响应
    """
    try:
        username = request.userName.replace("'", "''").strip()
        password = (request.passWord or "").strip()
        name = request.name.replace("'", "''").strip()
        email = (request.email or "").replace("'", "''").strip()
        code = (request.verificationCode or "").strip()
        phone = (request.phone or "").replace("'", "''").strip()

        if not username or not password or not name:
            return RegisterResponse(code=500, msg="注册失败", data="用户名/密码/姓名不能为空")
        if not email:
            return RegisterResponse(code=500, msg="注册失败", data="请输入邮箱")
        if not code:
            return RegisterResponse(code=500, msg="注册失败", data="请输入邮箱验证码")
        if not verify_code(email, code):
            return RegisterResponse(code=500, msg="注册失败", data="验证码错误或已过期，请重新获取")

        # 先检查用户名是否已存在
        check_query = f"SELECT id FROM patients WHERE username = '{username}'"
        check_result = SQLService.execute_query(check_query)
        
        if "查询未返回任何结果" not in check_result and "错误" not in check_result:
            return RegisterResponse(
                code=500,
                msg="注册失败",
                data="用户名已存在"
            )
        
        # 插入新用户（存 password_hash，不存明文）
        password_hash = hash_password(password)

        # 构建INSERT语句（邮箱必填已在上方校验）
        fields = ["username", "password_hash", "name", "email"]
        values = [f"'{username}'", f"'{password_hash}'", f"'{name}'", f"'{email}'"]
        
        if phone:
            fields.append("phone")
            values.append(f"'{phone}'")
        
        insert_query = f"INSERT INTO patients ({', '.join(fields)}) VALUES ({', '.join(values)})"
        result = SQLService.execute_update(insert_query)
        
        if "错误" in result:
            return RegisterResponse(
                code=500,
                msg="注册失败",
                data=result
            )
        
        # 获取新插入的用户ID
        get_user_query = f"SELECT id FROM patients WHERE username = '{username}'"
        user_result = SQLService.execute_query(get_user_query)
        
        # 解析用户ID（从查询结果中提取）
        try:
            # 查询结果格式可能是: "[{'id': 1}]"
            user_id_match = re.search(r"'id':\s*(\d+)", user_result)
            if user_id_match:
                user_id = user_id_match.group(1)
            else:
                user_id = "1"  # 默认值
        except:
            user_id = "1"
        
        return RegisterResponse(
            code=200,
            msg="注册成功",
            data=str(user_id)
        )
            
    except Exception as e:
        print(f"❌ /api/register 发生异常: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"注册失败: {str(e)}"
        )
