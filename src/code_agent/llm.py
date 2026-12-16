import os
import time
from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    PermissionDeniedError,
)
from pydantic import ValidationError
from .log import create_logger
from .schemas import BaseAnswer

load_dotenv()


# 剥掉模型返回外面那层 markdown 围栏：有的模型即使要求了 json_object，还是会返回 ```json ... ``` 这种包裹，
# 直接拿去 model_validate_json 会抛 ValidationError。第二个返回值告诉调用方"这次到底剥没剥"，用来决定打不打 warning
def strip_json_fence(raw: str) -> tuple[str, bool]:
    # 先去掉首尾空白：围栏前后经常各带一个换行
    text = raw.strip()

    if not text.startswith("```"):
        return raw, False

    # 确认有围栏才往下走：按行拆开，第一行是开头的 ``` 或 ```json，最后一行通常是对称的收尾 ```
    lines = text.splitlines()
    lines = lines[1:]

    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]

    cleaned = "\n".join(lines)

    # 剥不动（比如只有开头没有结尾）也照样返回，交给后面的 JSON 校验去报格式错误，这里不装作成功
    return cleaned, True


# 三类错误分开定义：cli 靠类型决定提示文案和退出码，不用去猜异常里的字符串
class ConfigError(Exception):
    # 配置问题：密钥缺失或无效、模型名或接口地址写错
    pass


class NetworkError(Exception):
    # 网络或服务端问题：连不上、超时、限流、服务端 5xx
    pass


class FormatError(Exception):
    # 模型返回的内容不符合约定的 JSON 结构
    pass


class LLMClient:
    def __init__(self):
        api_key = os.getenv("LLM_API_KEY")

        # 自己先判空，不依赖 SDK 的报错文案：文案会随版本改，我们的判断不能跟着失效
        if not api_key:
            raise ConfigError("没有找到 LLM_API_KEY，请检查项目根目录的 .env")

        self.client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("LLM_BASE_URL"),
        )
        self.model = os.getenv("LLM_MODEL","deepseek-chat")

    def chat(self,user_question:str)->BaseAnswer:
        # 每次进来取一次 logger：工厂里有判重，第二次只是拿回同一个对象，不会重复挂 handler
        logger = create_logger(__name__)

        system_prompt="""
        你是一个专业的编程助手。请严格返回JSON格式，不要多余文字、不要markdown标记。
        json必须包含两个key：
        - summary: 一句话总结回答
        - content: 详细回答正文
        """

        # debug 只记请求概要，不记问题原文：日志会长期留存，原文可能含代码或隐私，体积也不可控
        logger.debug(
            "准备请求：模型=%s 问题长度=%d",
            self.model,
            len(user_question),
        )

        # perf_counter 是单调的高精度计时器，专门用来量耗时；time.time() 会被系统校时影响，可能算出负数
        started_at = time.perf_counter()

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role":"system","content":system_prompt},
                    {"role":"user","content":user_question}
                ],
                temperature=0.1,
                response_format={"type":"json_object"}
            )

            result_text=response.choices[0].message.content

            # 解析前先剥一次围栏：剥过就说明模型没完全按格式返回，但这次还能救回来，记 warning 而不是 error
            cleaned_text, stripped = strip_json_fence(result_text)
            if stripped:
                logger.warning("模型返回带了 markdown 围栏，已自动剥掉")

            result =BaseAnswer.model_validate_json(cleaned_text)

            elapsed = time.perf_counter() - started_at

            # usage 可能是 None（有的厂商或代理不返回用量），取不到就记 0，不能让它把一次成功的调用变成报错
            if response.usage is None:
                prompt_tokens = 0
                completion_tokens = 0
            else:
                prompt_tokens = response.usage.prompt_tokens
                completion_tokens = response.usage.completion_tokens

            logger.info(
                "模型=%s 耗时=%.2f秒 prompt_tokens=%d completion_tokens=%d",
                self.model,
                elapsed,
                prompt_tokens,
                completion_tokens,
            )

            return result

        # 出错统一先记 error 再分类抛出：日志给排障看，用户看到哪句提示由 cli 那头决定
        # raise ... from e 把原始异常挂在原因链上，日志和 traceback 里还能追到根因
        except ValidationError as e:
            logger.error("模型返回格式不符合要求：%s", e)
            raise FormatError("模型返回不是约定的 JSON 结构") from e

        except (AuthenticationError, PermissionDeniedError) as e:
            logger.error("鉴权失败：%s", e)
            raise ConfigError("API Key 无效或没有权限，请检查 .env 里的 LLM_API_KEY") from e

        except NotFoundError as e:
            logger.error("接口地址不存在：%s", e)
            raise ConfigError("接口地址不存在，请检查 .env 里的 LLM_BASE_URL") from e

        except BadRequestError as e:
            logger.error("请求被拒绝：%s", e)
            raise ConfigError("请求被拒绝，多半是模型名写错，请检查 .env 里的 LLM_MODEL") from e

        # 顺序有讲究：APITimeoutError 是 APIConnectionError 的子类，必须写在父类前面，否则会被父类先接走
        except APITimeoutError as e:
            logger.error("请求超时：%s", e)
            raise NetworkError("请求超时，请稍后重试") from e

        except APIConnectionError as e:
            logger.error("连接失败：%s", e)
            raise NetworkError("无法连接到服务，请检查网络或代理") from e

        # 剩下的状态码错误（限流 429、服务端 5xx、409/422 等）统一按"服务暂时不可用"处理
        except APIStatusError as e:
            logger.error("服务端返回错误状态：%s", e)
            raise NetworkError("服务暂时不可用，请稍后重试") from e

        # 兜底：不硬塞进上面三类，免得把代码 bug 说成网络问题
        except Exception as e:
            logger.error("调用大模型失败：%s", e)
            raise RuntimeError(f"调用大模型失败: {e}") from e


