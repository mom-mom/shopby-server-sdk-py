"""스펙에 없는 enum 값을 응답 전체 실패 없이 받기 위한 타입.

샵바이는 기존 enum 필드에 값을 예고 없이 추가한다(예: payType 에 ``ROCKET_PAY``,
``EXTERNAL_ORDER``). 필드를 ``Literal[...]`` 로만 선언하면 값 하나 때문에 응답 전체가
ValidationError 로 떨어진다. 그래서 모델의 enum 필드는 다음 형태로 선언한다::

    pay_type: Literal["CREDIT_CARD", "ACCOUNT"] | UnknownEnumValue

- 선언된 값은 지금처럼 그냥 ``str`` 로 들어온다(``Literal`` 쪽이 먼저 매칭).
- 선언되지 않은 문자열만 ``UnknownEnumValue`` (``str`` 하위 클래스)로 들어온다.
  ``==`` 비교 · 직렬화(``model_dump``)는 일반 문자열과 같고, 미지의 값인지 확인하려면
  ``isinstance(v, UnknownEnumValue)`` 를 쓴다.
- 문자열이 아닌 값(숫자 등)은 지금처럼 검증 오류다.
- 처음 보는 값은 프로세스당 한 번 WARNING 로그를 남긴다 → SDK 에 값을 추가할 신호.

정적 타입은 ``Literal`` 후보가 그대로 남아 IDE 자동완성 · 타입 좁히기가 유지된다.
"""

import logging
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

logger = logging.getLogger(__name__)

_seen: set[str] = set()


class UnknownEnumValue(str):
    """SDK 가 아직 모르는 enum 값. ``str`` 과 똑같이 쓰면 된다."""

    __slots__ = ()

    @classmethod
    def _validate(cls, value: str) -> "UnknownEnumValue":
        if value not in _seen:
            _seen.add(value)
            logger.warning("shopby: SDK 에 선언되지 않은 enum 값 수신 %r — 모델 갱신 필요", value)
        return cls(value)

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(
            cls._validate,
            core_schema.str_schema(),
            serialization=core_schema.plain_serializer_function_ser_schema(str, when_used="always"),
        )

    def __repr__(self) -> str:
        return f"UnknownEnumValue({str.__repr__(self)})"
