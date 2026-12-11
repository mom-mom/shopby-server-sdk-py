"""응답의 미정의 enum 값을 응답 전체 실패 없이 받기 위한 타입.

샵바이는 기존 enum 필드에 값을 예고 없이 추가한다(예: payType 에 ``ROCKET_PAY``,
``EXTERNAL_ORDER``). 응답 모델의 enum 필드를 ``Literal[...]`` 로만 선언하면 값 하나 때문에
응답 전체가 ValidationError 로 떨어진다. 그래서 응답에 쓰이는 enum 은 다음 형태로 선언한다::

    pay_type: Literal["CREDIT_CARD", "ACCOUNT"] | UnknownEnumValue

- 선언된 값은 지금처럼 그냥 ``str`` 로 들어온다(``Literal`` 쪽이 먼저 매칭).
- 미정의 값은 **SDK 가 응답을 파싱할 때만**(``RESPONSE_CONTEXT``) ``UnknownEnumValue``
  (``str`` 하위 클래스)로 들어온다. 요청 · 직접 생성 등 그 밖의 검증에서는 지금처럼 오류라,
  요청 DTO 와 공유하는 타입이어도 요청 오타는 걸러진다.
- 미정의 값은 프로세스당 한 번 WARNING 로그를 남긴다 → SDK 에 값을 추가할 신호.
"""

import logging
from typing import Any

from pydantic import GetCoreSchemaHandler, ValidationInfo
from pydantic_core import CoreSchema, core_schema

logger = logging.getLogger(__name__)

RESPONSE_CONTEXT = {"shopby_response": True}
"""응답 파싱용 검증 context. ``handle_resp`` 가 넘기며, 직접 응답을 검증할 때도 쓸 수 있다."""

_seen: set[str] = set()


class UnknownEnumValue(str):
    """SDK 에 정의되지 않은 응답 enum 값. ``str`` 과 똑같이 쓰면 된다."""

    __slots__ = ()

    @classmethod
    def _validate(cls, value: str, info: ValidationInfo) -> "UnknownEnumValue":
        if not (info.context or {}).get("shopby_response"):
            raise ValueError("정의되지 않은 enum 값")
        if value not in _seen:
            _seen.add(value)
            logger.warning("shopby: SDK 에 정의되지 않은 enum 값 수신 %r — 모델 갱신 필요", value)
        return cls(value)

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.with_info_after_validator_function(
            cls._validate,
            core_schema.str_schema(),
            serialization=core_schema.plain_serializer_function_ser_schema(str, when_used="always"),
        )

    def __repr__(self) -> str:
        return f"UnknownEnumValue({str.__repr__(self)})"
