"""
模型管理模块
统一管理LLM和Embedding模型的加载
"""
import os
from pathlib import Path
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from ..config.settings import settings


class ModelManager:
    """模型管理器，使用单例模式管理模型实例"""
    
    _llm: Optional[ChatOpenAI] = None
    _embedding: Optional[HuggingFaceEmbeddings] = None
    
    @classmethod
    def get_llm(cls, streaming: bool = False) -> ChatOpenAI:
        """
        获取LLM模型实例（懒加载）
        
        Args:
            streaming: 是否开启流式输出。注意：单例模式下，第一次调用决定的配置。
                      为了灵活支持流式和非流式，这里可以根据需要重新创建或设置。
        """
        # 如果已经存在且 streaming 设置相同，直接返回
        # 考虑到不同场景可能需要不同设置，这里我们不做严格单例，或者在调用处通过参数控制
        return ChatOpenAI(
            model=settings.MODEL_NAME,
            openai_api_key=settings.MODEL_API_KEY,
            openai_api_base=settings.MODEL_API_BASE,
            temperature=settings.MODEL_TEMPERATURE,
            request_timeout=settings.MODEL_TIMEOUT,
            streaming=streaming  # 启用流式
        )
    
    @classmethod
    def _find_model_snapshot(cls, model_path: str) -> Optional[str]:
        """
        查找 Hugging Face 缓存中的模型快照路径
        
        Args:
            model_path: 模型路径（可能是缓存目录或模型ID）
            
        Returns:
            快照目录路径，如果找不到则返回 None
        """
        model_path_obj = Path(model_path)
        
        # 如果是目录且包含 snapshots 子目录
        if model_path_obj.is_dir():
            snapshots_dir = model_path_obj / "snapshots"
            if snapshots_dir.exists():
                # 查找所有快照目录
                snapshot_dirs = [d for d in snapshots_dir.iterdir() if d.is_dir()]
                if snapshot_dirs:
                    # 优先选择有 config.json 的快照目录
                    valid_snapshots = [
                        d for d in snapshot_dirs 
                        if (d / "config.json").exists()
                    ]
                    
                    if valid_snapshots:
                        # 如果有多个有效快照，选择最新的（按修改时间）
                        best_snapshot = max(valid_snapshots, key=lambda p: p.stat().st_mtime)
                        print(f"📁 找到 {len(valid_snapshots)} 个有效快照，使用: {best_snapshot.name}")
                        return str(best_snapshot)
                    else:
                        # 如果没有找到有 config.json 的，尝试最新的
                        latest_snapshot = max(snapshot_dirs, key=lambda p: p.stat().st_mtime)
                        print(f"⚠️  未找到包含 config.json 的快照，尝试使用: {latest_snapshot.name}")
                        return str(latest_snapshot)
        
        return None
    
    @classmethod
    def get_embedding(cls) -> HuggingFaceEmbeddings:
        """获取Embedding模型实例（懒加载）"""
        if cls._embedding is None:
            if not settings.EMBEDDING_MODEL:
                raise ValueError("EMBEDDING_MODEL配置项未设置")
            
            model_path = settings.EMBEDDING_MODEL
            
            # 尝试查找快照目录
            snapshot_path = cls._find_model_snapshot(model_path)
            if snapshot_path:
                print(f"📁 找到模型快照目录: {snapshot_path}")
                model_path = snapshot_path
            
            try:
                # 尝试加载模型，添加 trust_remote_code 参数以支持某些模型
                cls._embedding = HuggingFaceEmbeddings(
                    model_name=model_path,
                    model_kwargs={
                        'device': 'cuda' if settings.USE_GPU else 'cpu',
                        'trust_remote_code': True  # 允许执行远程代码（某些模型需要）
                    },
                    encode_kwargs={'normalize_embeddings': True}
                )
                print(f"✅ Embedding模型加载成功: {model_path}")
            except Exception as e:
                error_msg = f"❌ Embedding模型加载失败: {str(e)}"
                print(error_msg)
                print(f"   原始模型路径: {settings.EMBEDDING_MODEL}")
                if snapshot_path:
                    print(f"   使用的快照路径: {snapshot_path}")
                print("   可能原因：")
                print("   1. 模型文件不完整或损坏")
                print("   2. 模型配置文件缺失（config.json）")
                print("   3. 网络问题导致模型下载不完整")
                print("   解决方案：")
                print("   1. 检查 snapshots 目录下是否有 config.json 文件")
                print("   2. 如果使用本地路径，确保指向 snapshots 下的具体快照目录")
                print("   3. 或者使用模型ID（如 BAAI/bge-m3），让系统自动查找")
                print("   4. 尝试删除模型缓存目录，重新下载模型")
                raise RuntimeError(error_msg) from e
        return cls._embedding
    
    @classmethod
    def reset(cls):
        """重置模型实例（用于测试或重新加载）"""
        cls._llm = None
        cls._embedding = None
