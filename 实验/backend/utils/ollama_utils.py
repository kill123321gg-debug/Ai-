"""
Ollama工具模块 - 调用本地大模型进行智能评价
支持本地Ollama和Google Gemini API作为备选方案
"""
import requests
import json
from config import Config


class GeminiClient:
    """
    Gemini API客户端 - 用于调用Google Gemini大模型
    """
    
    def __init__(self, api_key="AIzaSyDdTENOetx_iA6qQ62P9NQpei5fTiRgYk0", model="gemini-2.5-flash"):
        """
        初始化Gemini客户端
        Args:
            api_key: Gemini API密钥
            model: 模型名称
        """
        self.api_key = api_key or Config.GEMINI_API_KEY
        self.model = model or Config.GEMINI_MODEL
        self.base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
    
    def generate(self, prompt, system_prompt=None, temperature=0.7, max_tokens=500):
        """
        生成文本
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数
        Returns:
            response: 生成的文本
        """
        if not self.api_key:
            print("Gemini API密钥未配置")
            return None
        
        url = f"{self.base_url}?key={self.api_key}"
        
        contents = []
        if system_prompt:
            contents.append({
                "role": "user",
                "parts": [{"text": f"系统提示: {system_prompt}\n\n{prompt}"}]
            })
        else:
            contents.append({
                "role": "user",
                "parts": [{"text": prompt}]
            })
        
        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "topP": 0.95,
                "topK": 40
            }
        }
        
        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            
            if 'candidates' in result and len(result['candidates']) > 0:
                candidate = result['candidates'][0]
                if 'content' in candidate and 'parts' in candidate['content']:
                    return candidate['content']['parts'][0].get('text', '')
            
            print(f"Gemini返回格式异常: {result}")
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"Gemini API请求错误: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"Gemini响应JSON解析错误: {e}")
            return None
    
    def check_connection(self):
        """
        检查API是否可用
        Returns:
            bool: API是否可用
        """
        if not self.api_key:
            return False
        
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models?key={self.api_key}"
            response = requests.get(url, timeout=10)
            return response.status_code == 200
        except:
            return False


class OllamaClient:
    """
    Ollama客户端 - 用于调用本地大模型
    """
    
    def __init__(self, base_url=None, model=None):
        """
        初始化Ollama客户端
        Args:
            base_url: Ollama服务地址
            model: 模型名称
        """
        self.base_url = base_url or Config.OLLAMA_BASE_URL
        self.model = model or Config.OLLAMA_MODEL
        self._available_models = None
    
    def get_available_models(self):
        """获取可用模型列表"""
        if self._available_models is not None:
            return self._available_models
        
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                models = response.json().get('models', [])
                self._available_models = [m.get('name', '') for m in models]
                return self._available_models
        except:
            pass
        return []
    
    def find_best_model(self):
        """查找最佳可用模型"""
        # 先尝试配置的模型
        if self.model in self.get_available_models():
            return self.model
        
        # 尝试不带tag的模型名
        model_base = self.model.split(':')[0]
        for m in self.get_available_models():
            if m.startswith(model_base):
                return m
        
        # 尝试备用模型列表
        for fallback in Config.FALLBACK_MODELS:
            if fallback in self.get_available_models():
                return fallback
        
        # 返回第一个可用的模型
        available = self.get_available_models()
        return available[0] if available else None
    
    def generate(self, prompt, system_prompt=None, temperature=0.7, max_tokens=500):
        """
        生成文本 - 使用chat API
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数
        Returns:
            response: 生成的文本
        """
        # 查找可用的模型
        model_name = self.find_best_model()
        if not model_name:
            print("No available model found")
            return "抱歉，暂时无法生成评价，请确保Ollama服务正在运行并已下载模型。"
        
        url = f"{self.base_url}/api/chat"
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result.get('message', {}).get('content', '')
        except requests.exceptions.RequestException as e:
            print(f"Ollama请求错误: {e}")
            return None
    
    def generate_stream(self, prompt, system_prompt=None, temperature=0.7):
        """
        流式生成文本
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
        Yields:
            response: 文本片段
        """
        url = f"{self.base_url}/api/chat"
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature
            }
        }
        
        try:
            response = requests.post(url, json=payload, stream=True, timeout=120)
            response.raise_for_status()
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if 'message' in data and 'content' in data['message']:
                        yield data['message']['content']
        except requests.exceptions.RequestException as e:
            print(f"Ollama流式请求错误: {e}")
            yield None
    
    def check_model(self):
        """
        检查模型是否可用
        Returns:
            bool: 模型是否可用
        """
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m.get('name', '').split(':')[0] for m in models]
                return any(self.model.split(':')[0] in name for name in model_names)
            return False
        except requests.exceptions.RequestException:
            return False


ollama_client = OllamaClient()
gemini_client = GeminiClient()


class AIServiceClient:
    """
    统一的AI服务客户端 - 自动选择Ollama或Gemini
    优先使用本地Ollama，如果不可用则使用Gemini API
    """
    
    def __init__(self):
        self.ollama = ollama_client
        self.gemini = gemini_client
        self.use_gemini_fallback = Config.USE_GEMINI_FALLBACK
        self._service_used = None
    
    @property
    def service_name(self):
        """获取当前使用的服务名称"""
        if self._service_used == 'gemini':
            return 'Gemini API'
        elif self._service_used == 'ollama':
            return 'Ollama'
        return '未知'
    
    def generate(self, prompt, system_prompt=None, temperature=0.7, max_tokens=500):
        """
        生成评价文本 - 自动选择可用服务
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数
        Returns:
            response: 生成的文本
        """
        # 先尝试Ollama
        if self.ollama.check_model():
            self._service_used = 'ollama'
            result = self.ollama.generate(prompt, system_prompt, temperature, max_tokens)
            if result:
                return result
        
        # Ollama不可用，尝试Gemini
        if self.use_gemini_fallback and self.gemini.api_key:
            self._service_used = 'gemini'
            result = self.gemini.generate(prompt, system_prompt, temperature, max_tokens)
            if result:
                return result
        
        # 都不可用
        return "抱歉，暂时无法生成评价，请确保Ollama服务正在运行或配置了Gemini API密钥。"
    
    def is_available(self):
        """检查是否有可用的AI服务"""
        if self.ollama.check_model():
            return True
        if self.use_gemini_fallback and self.gemini.api_key:
            return self.gemini.check_connection()
        return False


ai_client = AIServiceClient()


def check_connection():
    """检查AI服务连接状态"""
    return ai_client.is_available()


def get_available_models():
    """获取可用的模型列表"""
    models = []
    
    # 获取Ollama模型
    ollama_models = ollama_client.get_available_models()
    if ollama_models:
        models.extend([f"ollama:{m}" for m in ollama_models])
    
    # 添加Gemini模型
    if Config.USE_GEMINI_FALLBACK and Config.GEMINI_API_KEY:
        models.append(f"gemini:{Config.GEMINI_MODEL}")
    
    return models


SYSTEM_PROMPT = """你是一位专业的体育老师，擅长根据学生的体育考试成绩给出专业、鼓励性的评价。
请根据学生提供的考试信息，给出客观公正的评价，包括：
1. 对学生表现的肯定
2. 存在的不足和改进建议
3. 针对性的训练建议
请用中文回复，语言要简洁、温和、有鼓励性。"""


def build_system_prompt():
    """构建系统提示"""
    return SYSTEM_PROMPT


EXAM_TYPE_MAP = {
    'pull_up': '引体向上',
    'push_up': '俯卧撑',
    'sit_up': '仰卧起坐'
}


def build_exam_evaluation_prompt(exam_type, count, duration, student_name=None):
    """
    构建考试评价的Prompt
    Args:
        exam_type: 考试类型
        count: 动作计数
        duration: 考试时长(秒)
        student_name: 学生姓名
    Returns:
        str: 构建好的Prompt
    """
    exam_name = EXAM_TYPE_MAP.get(exam_type, exam_type)
    name = student_name or "同学"
    
    prompt = f"""请为{name}的{exam_name}考试进行评价。
考试信息：
- 项目：{exam_name}
- 完成数量：{count}次
- 用时：{duration}秒

请给出专业的评价和建议。"""
    return prompt
