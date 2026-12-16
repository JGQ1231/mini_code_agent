import os
import time
from dotenv import load_dotenv
from openai import OpenAI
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


class LLMClient:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("LLM_API_KEY"),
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

        # 出错先记 error 再原样抛出：日志是给排障看的，用户看到哪句提示由 cli 那头决定
        except ValidationError as e:
            logger.error("模型返回格式不符合要求：%s", e)
            raise RuntimeError(f"大模型返回格式不符合要求: {e}")
        except Exception as e:
            logger.error("调用大模型失败：%s", e)
            raise RuntimeError(f"调用大模型失败: {str(e)}")


