"""스펙에 없는 enum 값이 응답 전체를 깨뜨리지 않는지 (UnknownEnumValue)."""

import logging
from typing import Literal

import pytest
from pydantic import TypeAdapter, ValidationError

from shopby_sdk.base import BaseDto, UnknownEnumValue
from shopby_sdk.clients.order import OrderDetailResponse
from shopby_sdk.clients.products.models import ProductHistoriesResponse
from shopby_sdk.shop.product import ProductOptionsResponse


class _Sample(BaseDto):
    kind: Literal["A", "B"] | UnknownEnumValue
    kinds: list[Literal["A", "B"] | UnknownEnumValue] = []
    maybe: Literal["A", "B"] | UnknownEnumValue | None = None


def test_known_value_stays_plain_str():
    m = _Sample.model_validate({"kind": "A", "kinds": ["B"]})
    assert m.kind == "A"
    assert type(m.kind) is str
    assert type(m.kinds[0]) is str


def test_unknown_value_is_kept_as_unknown_enum_value():
    m = _Sample.model_validate({"kind": "NEW", "kinds": ["A", "NEWER"], "maybe": "X"})
    assert m.kind == "NEW"
    assert isinstance(m.kind, UnknownEnumValue)
    assert isinstance(m.kind, str)
    assert type(m.kinds[0]) is str
    assert isinstance(m.kinds[1], UnknownEnumValue)
    assert isinstance(m.maybe, UnknownEnumValue)


def test_unknown_value_serializes_like_plain_str():
    m = _Sample.model_validate({"kind": "NEW", "kinds": ["NEWER"]})
    assert m.model_dump(by_alias=True) == {"kind": "NEW", "kinds": ["NEWER"], "maybe": None}
    assert m.model_dump_json() == '{"kind":"NEW","kinds":["NEWER"],"maybe":null}'


def test_non_string_is_still_rejected():
    with pytest.raises(ValidationError):
        _Sample.model_validate({"kind": 1})


def test_unknown_value_logs_warning_once(caplog):
    with caplog.at_level(logging.WARNING, logger="shopby_sdk.base.open_enum"):
        _Sample.model_validate({"kind": "ONLY_ONCE_VALUE"})
        _Sample.model_validate({"kind": "ONLY_ONCE_VALUE"})
    assert sum("ONLY_ONCE_VALUE" in r.getMessage() for r in caplog.records) == 1


def test_new_pay_type_does_not_break_order_detail():
    """payType 에 SDK 미선언 값이 와도 주문 상세 응답 전체는 파싱된다."""
    detail = OrderDetailResponse.model_validate(
        {
            "orderNo": "202612100000000001",
            "payType": "SOMETHING_NEW_PAY",
            "payments": [{"paymentInfo": {"payType": "SOMETHING_NEW_PAY"}}],
            "claimInfos": [{"claimNo": 1, "claimStatusType": "CANCEL_SOMETHING_NEW"}],
        }
    )
    assert detail.pay_type == "SOMETHING_NEW_PAY"
    assert isinstance(detail.pay_type, UnknownEnumValue)
    assert isinstance(detail.claim_infos[0].claim_status_type, UnknownEnumValue)


def test_option_sale_type_variants_do_not_break_options():
    """v1.2.1 의 SOLD_OUT/SOLDOUT 사고 재발 방지 — 어느 표기가 와도 옵션 전체를 읽는다."""
    resp = ProductOptionsResponse.model_validate(
        {
            "type": "COMBINATION",
            "selectType": "FLAT",
            "flatOptions": [
                {"optionNo": 1, "saleType": "AVAILABLE", "stockCnt": 3},
                {"optionNo": 2, "saleType": "SOLDOUT", "stockCnt": 0},
                {"optionNo": 3, "saleType": "SOLD_OUT", "stockCnt": 0},
            ],
        }
    )
    sale_types = [o.sale_type for o in resp.flat_options]
    assert sale_types == ["AVAILABLE", "SOLDOUT", "SOLD_OUT"]
    assert isinstance(sale_types[2], UnknownEnumValue)


def test_bare_list_response_through_type_adapter():
    """handle_resp 와 같은 경로(TypeAdapter)로 bare list 응답에서도 미지의 값을 허용한다."""
    items = TypeAdapter(ProductHistoriesResponse).validate_python(
        [
            {
                "modifiedDate": "2026-12-10 10:00:00",
                "applyStatusType": "BRAND_NEW_STATUS",
                "saleStatusType": "ONSALE",
                "saleSettingStatusType": "AVAILABLE_FOR_SALE",
                "adminName": "a",
                "confirmAdminName": "b",
            }
        ]
    )
    assert isinstance(items[0].apply_status_type, UnknownEnumValue)
